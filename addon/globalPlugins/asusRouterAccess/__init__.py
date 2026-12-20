import os
from pathlib import Path
import subprocess

import addonHandler
import api
import config
import globalPluginHandler
import gui
from gui import guiHelper
from gui.settingsDialogs import NVDASettingsDialog, SettingsPanel
from inputCore import decide_executeGesture
from scriptHandler import script
import ui
import wx

from .address import PROTOCOL_MODES, normalize_addresses, panel_url
from .navigation import (
    MENU_NAME_MODES,
    SETTINGS,
    configured_scope,
    detach_router_documents,
    router_overlay_class,
    update_focused_document,
)
from .reading_cursor import note_gesture


addonHandler.initTranslation()


ADDON_TITLE = "ASUSWRT Accessibility"
ADDRESS_LABEL = _("Router addresses")
BROWSERS = (
    ("chrome", "Google Chrome", "Google/Chrome/Application/chrome.exe"),
    ("firefox", "Mozilla Firefox", "Mozilla Firefox/firefox.exe"),
    ("msedge", "Microsoft Edge", "Microsoft/Edge/Application/msedge.exe"),
)


def first_installed_browser(enabled):
    paths = (os.environ.get(name) for name in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LocalAppData"))
    roots = tuple(dict.fromkeys(Path(path) for path in paths if path))
    for browser, _label, relative_path in BROWSERS:
        if browser in enabled:
            for root in roots:
                executable = root / relative_path
                if executable.is_file():
                    return executable
    return None


class RouterSettingsPanel(SettingsPanel):
    title = ADDON_TITLE

    def makeSettings(self, settingsSizer):
        helper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
        settings = config.conf[SETTINGS]
        addresses, protocol_mode, _browsers = configured_scope(settings)
        self.address = helper.addLabeledControl(
            _("&Router addresses (one per line, without http:// or https://)"), wx.TextCtrl, style=wx.TE_MULTILINE,
            value="\n".join(addresses), size=(self.scaleSize(360), self.scaleSize(76)),
        )
        self.protocols = helper.addLabeledControl(
            _("Included &protocols"), wx.Choice,
            choices=[_("HTTP and HTTPS"), _("HTTP only"), _("HTTPS only")],
        )
        self.protocols.SetSelection(PROTOCOL_MODES.index(protocol_mode))
        self.auto_detect = helper.addItem(wx.CheckBox(
            self, label=_("Automatically &enable accessibility in supported browsers"),
        ))
        self.auto_detect.SetValue(settings["autoDetectBrowsers"])
        self.auto_detect.Bind(wx.EVT_CHECKBOX, self.update_browser_controls)
        browser_group = wx.StaticBoxSizer(wx.VERTICAL, self, _("Browsers in manual mode"))
        self.browsers = {}
        for browser, label, _executable in BROWSERS:
            check = wx.CheckBox(browser_group.GetStaticBox(), label=label)
            check.SetValue(browser in settings["browsers"])
            self.browsers[browser] = check
            browser_group.Add(check, flag=wx.ALL, border=self.scaleSize(4))
        helper.addItem(browser_group)
        self.update_browser_controls()
        self.menu_names = helper.addLabeledControl(
            _("Menu link &names"),
            wx.Choice,
            choices=[_("Add-on names"), _("ASUSWRT names"), _("Both names when different")],
        )
        self.menu_names.SetSelection(MENU_NAME_MODES.index(config.conf[SETTINGS]["menuNameMode"]))
        self.menu_group_headings = helper.addItem(wx.CheckBox(
            self, label=_("Show router menu groups as &headings"),
        ))
        self.menu_group_headings.SetValue(settings["showMenuGroupHeadings"])
        self.protect_cursor = helper.addItem(wx.CheckBox(
            self, label=_("Prevent unexpected &reading cursor movement"),
        ))
        self.protect_cursor.SetValue(settings["protectReadingCursor"])
        helper.addItem(wx.Button(self, label=_("&Open ASUS router interface"))).Bind(wx.EVT_BUTTON, self.open_panel)
        helper.addItem(wx.Button(self, label=_("&User guide"))).Bind(wx.EVT_BUTTON, self.open_help)

    def validated_addresses(self):
        try:
            return normalize_addresses(self.address.GetValue())
        except (ValueError, UnicodeError):
            self._validationErrorMessageBox(
                _("Enter one router address per line without http:// or https://. You can add a port, for example router.home:8443."),
                ADDRESS_LABEL,
            )
            self.address.SetFocus()
            return None

    def isValid(self):
        return self.validated_addresses() is not None

    def update_browser_controls(self, event=None):
        for check in self.browsers.values():
            check.Enable(not self.auto_detect.GetValue())

    def selected_browsers(self):
        return [browser for browser, check in self.browsers.items() if check.GetValue()]

    def onSave(self):
        addresses = normalize_addresses(self.address.GetValue())
        settings = config.conf[SETTINGS]
        previous_scope = configured_scope(settings)
        settings["addresses"] = list(addresses)
        settings["protocolMode"] = PROTOCOL_MODES[self.protocols.GetSelection()]
        settings["autoDetectBrowsers"] = self.auto_detect.GetValue()
        settings["browsers"] = self.selected_browsers()
        settings["menuNameMode"] = MENU_NAME_MODES[self.menu_names.GetSelection()]
        settings["showMenuGroupHeadings"] = self.menu_group_headings.GetValue()
        settings["protectReadingCursor"] = self.protect_cursor.GetValue()
        scope = configured_scope(settings)
        if scope != previous_scope:
            detach_router_documents(*scope)
        self.address.ChangeValue("\n".join(addresses))

    def open_panel(self, event):
        addresses = self.validated_addresses()
        if addresses is None:
            return
        url = panel_url(addresses[0], PROTOCOL_MODES[self.protocols.GetSelection()])
        try:
            if self.auto_detect.GetValue():
                os.startfile(url)
            else:
                executable = first_installed_browser(self.selected_browsers())
                if executable is None:
                    ui.message(_("Select an installed browser to open the router."))
                    return
                subprocess.Popen([str(executable), url])
        except OSError:
            ui.message(_("Could not open the ASUS router interface."))

    def open_help(self, event):
        path = addonHandler.getCodeAddon().getDocFilePath()
        if path is None:
            ui.message(_("Could not open the user guide."))
            return
        try:
            os.startfile(path)
        except OSError:
            ui.message(_("Could not open the user guide."))


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self._router_buffer_check = None
        config.conf.spec[SETTINGS] = {
            "address": "string(default='')",
            "addresses": "string_list(default=list())",
            "includeHttp": "boolean(default=True)",
            "protocolMode": "option('', 'both', 'http', 'https', default='')",
            "autoDetectBrowsers": "boolean(default=True)",
            "browsers": "string_list(default=list('chrome', 'firefox', 'msedge'))",
            "menuNameMode": "option('addon', 'router', 'both', default='addon')",
            "showMenuGroupHeadings": "boolean(default=False)",
            "protectReadingCursor": "boolean(default=True)",
        }
        NVDASettingsDialog.categoryClasses.append(RouterSettingsPanel)
        decide_executeGesture.register(note_gesture)

    def terminate(self):
        self._cancel_router_buffer_check()
        decide_executeGesture.unregister(note_gesture)
        detach_router_documents()
        NVDASettingsDialog.categoryClasses.remove(RouterSettingsPanel)
        super().terminate()

    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        overlay = router_overlay_class(obj, *configured_scope(config.conf[SETTINGS]))
        if overlay:
            clsList.insert(0, overlay)

    def event_gainFocus(self, obj, nextHandler):
        try:
            self._cancel_router_buffer_check()
            pending = update_focused_document(obj, *configured_scope(config.conf[SETTINGS]))
            if pending is not None:
                self._router_buffer_check = wx.CallLater(125, self._check_router_buffer, pending, 63)
        finally:
            nextHandler()

    def _cancel_router_buffer_check(self):
        if self._router_buffer_check is not None:
            self._router_buffer_check.Stop()
            self._router_buffer_check = None

    def _check_router_buffer(self, buffer, retries):
        self._router_buffer_check = None
        focus = api.getFocusObject()
        if focus is None or focus.treeInterceptor is not buffer:
            return
        if buffer.isReady:
            update_focused_document(focus, *configured_scope(config.conf[SETTINGS]))
        elif retries:
            self._router_buffer_check = wx.CallLater(125, self._check_router_buffer, buffer, retries - 1)

    @script(
        description=_("Opens ASUSWRT Accessibility settings."),
        category=ADDON_TITLE,
    )
    def script_openRouter(self, gesture):
        wx.CallAfter(self.open_settings)

    def open_settings(self):
        for window in wx.GetTopLevelWindows():
            if isinstance(window, NVDASettingsDialog) and window.IsShown() and window.IsEnabled():
                index = window.categoryClasses.index(RouterSettingsPanel)
                window.Raise()
                window.catListCtrl.Select(index)
                window.catListCtrl.Focus(index)
                window.catListCtrl.EnsureVisible(index)
                window.catListCtrl.SetFocus()
                return
        gui.mainFrame.popupSettingsDialog(NVDASettingsDialog, RouterSettingsPanel)

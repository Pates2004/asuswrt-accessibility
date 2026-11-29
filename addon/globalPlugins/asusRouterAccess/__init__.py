import os
from pathlib import Path
import subprocess

import addonHandler
import config
import globalPluginHandler
import gui
from gui import guiHelper
from gui.settingsDialogs import NVDASettingsDialog, SettingsPanel
from scriptHandler import script
import ui
import wx

from .address import DEFAULT_ADDRESS, normalize_address
from .navigation import (
    MENU_NAME_MODES,
    SETTINGS,
    detach_router_documents,
    router_overlay_class,
    update_focused_document,
)


addonHandler.initTranslation()


ADDON_TITLE = "ASUSWRT Accessibility"
ADDRESS_LABEL = _("Router address")


def installed_browsers():
    locations = (
        ("Google Chrome", "Google/Chrome/Application/chrome.exe"),
        ("Mozilla Firefox", "Mozilla Firefox/firefox.exe"),
        ("Microsoft Edge", "Microsoft/Edge/Application/msedge.exe"),
    )
    paths = (os.environ.get(name) for name in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LocalAppData"))
    roots = tuple(dict.fromkeys(Path(path) for path in paths if path))
    for label, relative_path in locations:
        for root in roots:
            executable = root / relative_path
            if executable.is_file():
                yield label, executable
                break


class RouterSettingsPanel(SettingsPanel):
    title = ADDON_TITLE

    def makeSettings(self, settingsSizer):
        helper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
        self.address = helper.addLabeledControl(
            _("&Router address"), wx.TextCtrl,
            value=config.conf[SETTINGS]["address"], size=(self.scaleSize(290), -1),
        )
        self.browsers = tuple(installed_browsers()) + ((_("System default browser"), None),)
        self.browser = helper.addLabeledControl(
            _("&Browser"), wx.Choice, choices=[label for label, _ in self.browsers],
        )
        self.browser.SetSelection(0)
        self.menu_names = helper.addLabeledControl(
            _("Menu link &names"),
            wx.Choice,
            choices=[_("Add-on names"), _("ASUSWRT names"), _("Both names when different")],
        )
        self.menu_names.SetSelection(MENU_NAME_MODES.index(config.conf[SETTINGS]["menuNameMode"]))
        self.menu_order = helper.addLabeledControl(
            _("Menu link speech &order"),
            wx.Choice,
            choices=[_("Link, then name"), _("Name, then link")],
        )
        self.menu_order.SetSelection(0 if config.conf[SETTINGS]["menuRoleFirst"] else 1)
        helper.addItem(wx.Button(self, label=_("&Open ASUS router interface"))).Bind(wx.EVT_BUTTON, self.open_panel)
        helper.addItem(wx.Button(self, label=_("&User guide"))).Bind(wx.EVT_BUTTON, self.open_help)

    def validated_address(self):
        try:
            return normalize_address(self.address.GetValue())
        except (ValueError, UnicodeError):
            self._validationErrorMessageBox(
                _("Enter the router's IP address or hostname. For HTTPS, enter the full address starting with https://."),
                ADDRESS_LABEL,
            )
            self.address.SetFocus()
            return None

    def isValid(self):
        return self.validated_address() is not None

    def onSave(self):
        address = normalize_address(self.address.GetValue())
        settings = config.conf[SETTINGS]
        previous_address = settings["address"]
        settings["address"] = address
        settings["menuNameMode"] = MENU_NAME_MODES[self.menu_names.GetSelection()]
        settings["menuRoleFirst"] = self.menu_order.GetSelection() == 0
        if address != previous_address:
            detach_router_documents(address)
        self.address.ChangeValue(address)

    def open_panel(self, event):
        address = self.validated_address()
        if address is None:
            return
        _, executable = self.browsers[self.browser.GetSelection()]
        try:
            if executable is None:
                os.startfile(address)
            else:
                subprocess.Popen([str(executable), address])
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
        config.conf.spec[SETTINGS] = {
            "address": f"string(default='{DEFAULT_ADDRESS}')",
            "menuNameMode": "option('addon', 'router', 'both', default='addon')",
            "menuRoleFirst": "boolean(default=True)",
        }
        NVDASettingsDialog.categoryClasses.append(RouterSettingsPanel)

    def terminate(self):
        detach_router_documents()
        NVDASettingsDialog.categoryClasses.remove(RouterSettingsPanel)
        super().terminate()

    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        overlay = router_overlay_class(obj, config.conf[SETTINGS]["address"])
        if overlay:
            clsList.insert(0, overlay)

    def event_gainFocus(self, obj, nextHandler):
        try:
            update_focused_document(obj, config.conf[SETTINGS]["address"])
        finally:
            nextHandler()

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

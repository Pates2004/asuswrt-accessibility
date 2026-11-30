import os

import addonHandler
import config
import globalPluginHandler
import gui
from gui import guiHelper
from gui.settingsDialogs import NVDASettingsDialog, SettingsPanel
from scriptHandler import script
import ui
import wx

from .address import configured_addresses, normalize_addresses, panel_url
from .navigation import (
    MENU_NAME_MODES,
    SETTINGS,
    detach_router_documents,
    router_overlay_class,
    update_focused_document,
)


addonHandler.initTranslation()


ADDON_TITLE = "ASUSWRT Accessibility"
ADDRESS_LABEL = _("Router addresses")


class RouterSettingsPanel(SettingsPanel):
    title = ADDON_TITLE

    def makeSettings(self, settingsSizer):
        helper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
        settings = config.conf[SETTINGS]
        self.address = helper.addLabeledControl(
            _("&Router addresses (one per line, without http:// or https://)"), wx.TextCtrl, style=wx.TE_MULTILINE,
            value="\n".join(configured_addresses(settings)), size=(self.scaleSize(360), self.scaleSize(76)),
        )
        self.include_http = helper.addItem(wx.CheckBox(self, label=_("Include &HTTP and HTTPS (clear for HTTPS only)")))
        self.include_http.SetValue(settings["includeHttp"])
        self.menu_names = helper.addLabeledControl(
            _("Menu link &names"),
            wx.Choice,
            choices=[_("Add-on names"), _("ASUSWRT names"), _("Both names when different")],
        )
        self.menu_names.SetSelection(MENU_NAME_MODES.index(config.conf[SETTINGS]["menuNameMode"]))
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

    def onSave(self):
        addresses = normalize_addresses(self.address.GetValue())
        include_http = self.include_http.GetValue()
        settings = config.conf[SETTINGS]
        changed_scope = addresses != configured_addresses(settings) or include_http != settings["includeHttp"]
        settings["addresses"] = list(addresses)
        settings["includeHttp"] = include_http
        settings["menuNameMode"] = MENU_NAME_MODES[self.menu_names.GetSelection()]
        if changed_scope:
            detach_router_documents(addresses, include_http)
        self.address.ChangeValue("\n".join(addresses))

    def open_panel(self, event):
        addresses = self.validated_addresses()
        if addresses is None:
            return
        try:
            os.startfile(panel_url(addresses[0], self.include_http.GetValue()))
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
            "address": "string(default='')",
            "addresses": "string_list(default=list())",
            "includeHttp": "boolean(default=True)",
            "menuNameMode": "option('addon', 'router', 'both', default='addon')",
        }
        NVDASettingsDialog.categoryClasses.append(RouterSettingsPanel)

    def terminate(self):
        detach_router_documents()
        NVDASettingsDialog.categoryClasses.remove(RouterSettingsPanel)
        super().terminate()

    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        settings = config.conf[SETTINGS]
        overlay = router_overlay_class(obj, configured_addresses(settings), settings["includeHttp"])
        if overlay:
            clsList.insert(0, overlay)

    def event_gainFocus(self, obj, nextHandler):
        try:
            settings = config.conf[SETTINGS]
            update_focused_document(obj, configured_addresses(settings), settings["includeHttp"])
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

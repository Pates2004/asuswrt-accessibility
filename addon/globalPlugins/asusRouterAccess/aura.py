from urllib.parse import urlsplit

import addonHandler
import api
from comtypes import COMError
import gui
import mouseHandler
import ui
import winUser
import wx


addonHandler.initTranslation()


AURA_PATH = "/light_effect/light_effect.html"
AURA_SWITCHES = {
    "ledg_scheme_switch": _("Aura RGB lighting"),
    "ledg_night_mode_switch": _("Aura RGB night mode"),
}


def ancestor_chain(obj, limit=14):
    while obj is not None and limit:
        yield obj
        obj = obj.parent
        limit -= 1


def element_id(obj):
    return getattr(obj, "IA2Attributes", {}).get("id", "")


def in_aura_frame(obj):
    for parent in ancestor_chain(obj):
        if getattr(getattr(parent, "role", None), "name", None) != "DOCUMENT":
            continue
        try:
            url = parent.IAccessibleObject.accValue(0)
        except (AttributeError, COMError):
            return False
        return bool(url and urlsplit(url).path == AURA_PATH)
    return False


def apply_hue(buffer, control, degrees):
    if api.getFocusObject().treeInterceptor is not buffer:
        ui.message(_("Return to the tab with the Aura RGB settings."))
        return
    try:
        bounds = control.location
        if bounds and bounds.width >= 24 and bounds.height >= 3 and in_aura_frame(control):
            x = bounds.left + round((bounds.width - 1) * degrees / 359)
            y = bounds.top + bounds.height // 2
            target = api.getDesktopObject().objectFromPoint(x, y)
            if any(node == control for node in ancestor_chain(target)):
                previous = winUser.getCursorPos()
                try:
                    winUser.setCursorPos(x, y)
                    mouseHandler.doPrimaryClick()
                finally:
                    winUser.setCursorPos(*previous)
                return
    except (COMError, AttributeError, RuntimeError):
        pass
    ui.message(_("The Aura RGB palette is unavailable. Check the selected effect and try again."))


class HueDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title=_("Aura RGB color"))
        layout = wx.BoxSizer(wx.VERTICAL)
        name = _("Hue in degrees from 0 to 359")
        layout.Add(wx.StaticText(self, label=name), 0, wx.ALL, 10)
        self.hue = wx.TextCtrl(self)
        self.hue.SetName(name)
        layout.Add(self.hue, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        layout.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 10)
        self.SetSizerAndFit(layout)
        self.Bind(wx.EVT_BUTTON, self.submit, id=wx.ID_OK)
        self.hue.SetFocus()
        self.degrees = None

    def submit(self, event):
        try:
            degrees = int(self.hue.GetValue())
        except ValueError:
            degrees = -1
        if not 0 <= degrees <= 359:
            ui.message(_("Enter a number from 0 to 359."))
            self.hue.SetFocus()
            return
        self.degrees = degrees
        self.EndModal(wx.ID_OK)


def show_hue_dialog(buffer, control):
    if not in_aura_frame(control):
        buffer._activateNVDAObject(control)
        return
    gui.mainFrame.prePopup()
    try:
        with HueDialog(gui.mainFrame) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return
            degrees = dialog.degrees
    finally:
        gui.mainFrame.postPopup()
    control.scrollIntoView()
    wx.CallLater(180, apply_hue, buffer, control, degrees)

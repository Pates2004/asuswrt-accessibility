import os
from pathlib import Path
import subprocess

import config
import globalPluginHandler
import gui
from gui import guiHelper
from gui.settingsDialogs import NVDASettingsDialog, SettingsPanel
from scriptHandler import script
import ui
import wx

from .address import DEFAULT_ADDRESS, normalize_address
from .navigation import router_overlay_class, update_focused_document


ADDON_DIRECTORY = Path(__file__).resolve().parents[2]
ADDON_TITLE = "ASUSWRT Accessibility"
SETTINGS = "asusRouterAccess"
ADDRESS_LABEL = "Adres routera"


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
            "&Adres routera", wx.TextCtrl,
            value=config.conf[SETTINGS]["address"], size=(self.scaleSize(290), -1),
        )
        self.browsers = tuple(installed_browsers()) + (("Przeglądarka domyślna systemu", None),)
        self.browser = helper.addLabeledControl(
            "&Przeglądarka", wx.Choice, choices=[label for label, _ in self.browsers],
        )
        self.browser.SetSelection(0)
        helper.addItem(wx.Button(self, label="&Otwórz panel ASUS")).Bind(wx.EVT_BUTTON, self.open_panel)
        helper.addItem(wx.Button(self, label="&Instrukcja obsługi")).Bind(wx.EVT_BUTTON, self.open_help)

    def validated_address(self):
        try:
            return normalize_address(self.address.GetValue())
        except (ValueError, UnicodeError):
            self._validationErrorMessageBox(
                "Wpisz adres IP lub nazwę routera. Dla HTTPS wpisz pełny adres z https://.",
                ADDRESS_LABEL,
            )
            self.address.SetFocus()
            return None

    def isValid(self):
        return self.validated_address() is not None

    def onSave(self):
        address = normalize_address(self.address.GetValue())
        config.conf[SETTINGS]["address"] = address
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
            ui.message("Nie udało się otworzyć panelu ASUS.")

    def open_help(self, event):
        try:
            os.startfile(ADDON_DIRECTORY / "doc" / "pl" / "readme.html")
        except OSError:
            ui.message("Nie udało się otworzyć instrukcji obsługi.")


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        config.conf.spec[SETTINGS] = {"address": f"string(default='{DEFAULT_ADDRESS}')"}
        NVDASettingsDialog.categoryClasses.append(RouterSettingsPanel)

    def terminate(self):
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
        description="Otwiera ustawienia ASUSWRT Accessibility.",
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

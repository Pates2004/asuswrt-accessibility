from itertools import islice
import re

import addonHandler
import api
from comtypes import COMError
from controlTypes import Role


addonHandler.initTranslation()


DASHBOARD_PATH = "/GameDashboard.asp"
TRAFFIC_ANALYZER_PATH = "/TrafficAnalyzer_Statistic.asp"
CHARTS = {
    "/Main_TrafficMonitor_realtime.asp": (
        ("rx-current", "rx-avg"), _("Real-time traffic measurements"), (
            (_("Receiving"), (
                (_("Current rate"), "rx-current"), (_("Average rate"), "rx-avg"),
                (_("Peak rate"), "rx-max"), (_("Total transfer"), "rx-total"),
            )),
            (_("Sending"), (
                (_("Current rate"), "tx-current"), (_("Average rate"), "tx-avg"),
                (_("Peak rate"), "tx-max"), (_("Total transfer"), "tx-total"),
            )),
            (_("Vertical chart scale"), (
                ("25%", "xpst2"), ("50%", "xpst1"), ("70%", "xpst0"), (_("Maximum scale value"), "xpst3"),
            )),
        ),
    ),
    TRAFFIC_ANALYZER_PATH: (
        ("graphical_info_block", "total_traffic_field"), _("Traffic Analyzer measurements"), ((None, (
            (_("Total traffic"), "total_traffic_field"),
            (_("Selected traffic"), "current_traffic_field"),
            (_("Share of total traffic"), "current_traffic_percent_field"),
        )),),
    ),
    DASHBOARD_PATH: (
        ("download_traffic", "upload_traffic"), _("Dashboard network measurements"), ((None, (
            (_("Downloaded"), "download_traffic"), (_("Uploaded"), "upload_traffic"),
            (_("Average latency"), "pingAvg"), (_("Average jitter"), "jitterAvg"),
        )),),
    ),
    "/AdaptiveQoS_Bandwidth_Monitor.asp": (
        ("download_speed", "download_unit"), _("Bandwidth Monitor measurements"), ((None, (
            (_("Download rate"), "download_speed", "download_unit"),
            (_("Upload rate"), "upload_speed", "upload_unit"),
        )),),
    ),
}

UNIT = r"(?:[kmgti]{0,2}(?:b(?:its?)?|bytes?)(?:/s|ps)?|ms|%)"
MEASUREMENT = re.compile(rf"[+\-−]?[0-9][0-9 .,]*\s*(?:{UNIT})?", re.IGNORECASE)
TRANSFER_UNIT = re.compile(rf"(?<![a-z]){UNIT}(?![a-z])", re.IGNORECASE)
DASHBOARD_TIME = re.compile(r"\b\d{1,2}:\d{2}:\d{2}(?:\s?[AP]M)?\b", re.IGNORECASE)
DASHBOARD_SENT_HEADERS = frozenset(("sending", "transmit", "transmitted", "transmission", "transmisja"))
DASHBOARD_RECEIVED_HEADERS = frozenset(("receiving", "receive", "received", "reception", "odbiór"))
_showing_chart = False


def measurement(value):
    text = " ".join((value or "").split())
    return text if MEASUREMENT.fullmatch(text) else ""


def chart_anchor_title(path, element_id, has_element):
    chart = CHARTS.get(path)
    if chart:
        primary, secondary = chart[0]
        if element_id == primary or (element_id == secondary and not has_element(primary)):
            return chart[1]
    return None


def chart_rows(groups, read_text):
    rows = []
    for title, metrics in groups:
        for label, identifier, *unit_sources in metrics:
            value = measurement(read_text(identifier))
            if value and unit_sources and not TRANSFER_UNIT.search(value):
                unit = TRANSFER_UNIT.search(read_text(unit_sources[0]) or "")
                if unit:
                    value = f"{value} {unit.group()}"
            if value:
                rows.append((f"{title} — {label}" if title else label, value))
    return rows


def dashboard_samples(chart):
    pending = [(chart, 0)]
    while pending:
        obj, depth = pending.pop(0)
        if obj.role != Role.TABLE:
            if depth < 4 and obj.role in (Role.SECTION, Role.GROUPING, Role.TEXTFRAME, Role.PANE, Role.UNKNOWN):
                pending.extend((child, depth + 1) for child in islice(obj.children, 8))
            continue
        entries = iter(obj.children)
        header = next(entries, None)
        if not header or header.childCount != 3:
            continue
        columns = [" ".join((cell.name or "").casefold().split()) for cell in header.children]
        if len(columns) != 3 or columns[0] != "date":
            continue
        sent_column = next((index for index in (1, 2) if columns[index] in DASHBOARD_SENT_HEADERS), None)
        received_column = next((index for index in (1, 2) if columns[index] in DASHBOARD_RECEIVED_HEADERS), None)
        if sent_column is None or received_column is None:
            continue
        directions = ((_("Sending"), sent_column), (_("Receiving"), received_column))
        rows = []
        for entry in islice(entries, 90):
            if entry.role != Role.TABLEROW or entry.childCount != 3:
                continue
            cells = entry.children
            if len(cells) != 3:
                continue
            time = DASHBOARD_TIME.search(cells[0].name or "")
            if not time:
                continue
            for label, column in directions:
                value = measurement(cells[column].name)
                if value and not TRANSFER_UNIT.search(value):
                    # The dashboard table's traffic values are in KB/s.
                    rows.append((f"{label} — {time.group()}", f"{value} KB/s"))
        return rows
    return []


def show_chart(controller):
    global _showing_chart
    if _showing_chart or not controller.is_attached or api.getFocusObject().treeInterceptor is not controller.buffer:
        return
    import gui
    import ui
    import wx

    _anchor, title, groups = CHARTS[controller.path]
    rows = chart_rows(groups, controller.text_for_identifier)
    if controller.path == DASHBOARD_PATH:
        try:
            chart = controller.item_for_identifier("area_chart")
            if chart and chart.obj:
                rows.extend(dashboard_samples(chart.obj))
        except (COMError, AttributeError, LookupError):
            pass
    if not rows:
        ui.message(_("No current measurements are available."))
        return
    _showing_chart = True
    try:
        gui.mainFrame.prePopup()
        with wx.Dialog(gui.mainFrame, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER) as dialog:
            layout = wx.BoxSizer(wx.VERTICAL)
            data = wx.ListCtrl(dialog, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
            data.SetName(_("Measurements"))
            data.SetMinSize(dialog.FromDIP((530, 250)))
            data.InsertColumn(0, _("Measurement"), width=dialog.FromDIP(340))
            data.InsertColumn(1, _("Value"), width=dialog.FromDIP(140))
            for index, (label, value) in enumerate(rows):
                data.InsertItem(index, label)
                data.SetItem(index, 1, value)
            layout.Add(data, 1, wx.EXPAND | wx.ALL, 10)
            close = wx.Button(dialog, wx.ID_CANCEL, label=_("&Close"))
            layout.Add(close, 0, wx.ALIGN_RIGHT | wx.RIGHT | wx.BOTTOM, 10)
            dialog.SetEscapeId(wx.ID_CANCEL)
            close.Bind(wx.EVT_BUTTON, lambda event: dialog.EndModal(wx.ID_CANCEL))

            def close_on_escape(event):
                if event.GetKeyCode() == wx.WXK_ESCAPE:
                    dialog.EndModal(wx.ID_CANCEL)
                else:
                    event.Skip()

            dialog.Bind(wx.EVT_CHAR_HOOK, close_on_escape)
            dialog.SetSizerAndFit(layout)
            data.SetFocus()
            data.Select(0)
            data.Focus(0)
            dialog.ShowModal()
    finally:
        _showing_chart = False
        gui.mainFrame.postPopup()

from functools import lru_cache
from itertools import islice
import re
from urllib.parse import urlsplit
from weakref import WeakSet

import addonHandler
import api
import browseMode
import config
from comtypes import COMError
from controlTypes import OutputReason, Role, State
from logHandler import log
from NVDAObjects.IAccessible import IAccessible
import textInfos
from virtualBuffers import VBufStorage_findMatch_notEmpty, VBufStorage_findMatch_word
from virtualBuffers.gecko_ia2 import Gecko_ia2

from .address import configured_addresses, is_router_document
from .charts import CHARTS, chart_anchor_title, show_chart
from .vpn_state import VPN_SERVER_PATH, VPN_SWITCH_CLASS, visible_switch_state


addonHandler.initTranslation()


ID = "IAccessible2::attribute_id"
CLASS = "IAccessible2::attribute_class"
TAG = "IAccessible2::attribute_tag"
CLICK = "IAccessibleAction_click"
SETTINGS = "asusRouterAccess"
MENU_NAME_MODES = ("addon", "router", "both")
MENU_LANDMARK_IDS = ("mainMenu", "tabMenu")
ROUTER_NAVIGATIONS = WeakSet()
HEADING_LEVELS = {
    "formfonttitle": 1, "login-title-desc": 1, "pageTitle": 1, "titleMain": 1,
    "menu_Split": 2, "rog-title": 2, "formfontsubtitle": 2, "profile_setting_title": 2,
}
HEADING_IDS = {"welcomeTitle": 1, "chpass_title": 2}
LANDMARKS = {
    "mainMenu": ("navigation", _("Router menu")),
    "tabMenu": ("navigation", _("Settings")),
    "FormTitle": ("main", None),
}
LINK_NAMES = {
    "Advanced_Wireless_Content_menu": "Wi-Fi",
    "Advanced_BasicFirewall_Content_menu": _("Firewall"),
    "QIS_wizard_menu": _("Quick Internet Setup"),
    "SDN_menu": _("Networks and profiles"),
    "adguard_ad_container_top": _("AdGuard DNS website"),
}
ACTION_NAMES = {
    "button": _("Log in"),
    "bottom_help_FAQ_icon": _("Search ASUS Help"),
    "vpns_clientlist_add": _("Add a VPN user account"),
    "iconInternet": _("Internet connection details"),
    "iconRouter": _("Router details"),
    "iconClient": _("List of devices on the network"),
    "iconAMesh": _("AiMesh details"),
    "hue_bar": _("Choose Aura RGB color"),
    "default_set": _("Restore the default Aura RGB color"),
    "boundary_left": _("Previous Aura RGB effects"),
    "boundary_right": _("Next Aura RGB effects"),
    "welcome_button": _("Create a new network"),
    "function_help": _("Help for this section"),
    "connect_status": _("Internet connection status"),
    "reboot_status": _("Router status details"),
    "ark_mals_chart": _("Malicious websites chart"),
    "ad_radio_dualwan_enable": _("Dual WAN"),
    "radio_wps_enable": "WPS",
    "radio_VTS_enable": _("Port forwarding"),
    "radio_IG_enable": "Instant Guard",
    "switch_webs_update_enable": _("Automatic firmware updates"),
    "boost_aura": _("Select Aura RGB for the Boost button"),
    "reCaptcha": _("Refresh CAPTCHA image"),
}
PAGE_ACTION_NAMES = {
    "/Advanced_WMode_Content.asp": {"pull_arrow": _("Choose a wireless device")},
    "/Advanced_DHCP_Content.asp": {"pull_arrow": _("Choose a device for the DHCP reservation")},
    "/Advanced_GWStaticRoute_Content.asp": {"pull_arrow": _("Choose a device for the route gateway")},
    "/Advanced_WANPort_Content.asp": {"pull_arrow": _("Choose a Dual WAN monitoring target")},
    "/Main_Analysis_Content.asp": {
        "pull_arrow": _("Choose an Internet service"),
        "cmdBtn": _("Run network diagnostics"),
    },
    "/Main_Netstat_Content.asp": {"cmdBtn": _("Run Netstat")},
    "/Main_WOL_Content.asp": {"cmdBtn": _("Wake the selected device"), "pull_arrow": _("Choose a device to wake")},
}
PAGE_ACTION_IDS = frozenset(identifier for names in PAGE_ACTION_NAMES.values() for identifier in names)
FIELD_NAMES = {
    "login_username": _("Username"),
    "login_passwd": _("Password"),
    "captcha_text": _("Code from the image"),
    "lan_ipaddr": _("Router LAN IP address"),
    "wan_proto_menu": _("WAN connection type"),
    "dns_priv_override": _("Override DNS privacy settings"),
    "dnspriv_enable": _("DNS privacy protocol"),
    "tmp_dhcp_clientid_type": _("DHCP client identifier type"),
    "FAQ_input": _("Search ASUS Help"),
    "game_priority_enable": _("Gaming traffic priority"),
    "scale_unit": _("Chart scale"),
    "datepicker": _("Date"),
    "duration_option": _("Report period"),
    "traffic_unit": _("Traffic unit"),
    "client_option": _("Device"),
    "pptpd_clientlist_username": _("VPN username"),
    "pptpd_clientlist_password": _("VPN password"),
    "vpnc_des_edit": _("VPN profile name"),
    "ssk_wgc_priv": _("WireGuard private key"),
    "pptpd_sr_ipaddr": _("Network address for the VPN route"),
    "pptpd_sr_netmask": _("Subnet mask for the VPN route"),
    "ark_mals_switch": _("Block malicious websites"),
    "ark_adblock_switch": _("Block ads"),
    "ark_tracker_switch": _("Block trackers"),
    "radio_web_restrict_enable": _("Website and app filtering"),
    "radio_ParentControl_enable": _("Parental controls"),
    "radio_block_all": _("Pause Internet access"),
    "adguard_enable": "AdGuard DNS",
    "apps_analysis_enable": _("App analysis"),
    "traffic_analysis_enable": _("Network traffic analysis"),
    "daterange": _("Date range"),
    "daterange_input": _("Date range"),
    "ark_mals-tab": _("Malicious websites"),
    "ark_adblock-tab": _("Ads"),
    "ark_tracker-tab": _("Trackers"),
    "msglength": _("Message to ASUS"),
    "gen_tarball_id": _("Generate a diagnostic archive"),
    "attach_syslog_id": _("Attach the system log"),
    "attach_cfgfile_id": _("Attach the router configuration"),
    "attach_wlanlog_id": _("Attach the Wi-Fi log"),
    "http_username": _("Router administrator username"),
    "http_passwd": _("Router administrator password"),
    "http_passwd_confirm": _("Confirm the administrator password"),
    "http_passwd_cur": _("Current router administrator password"),
    "http_passwd_new": _("New router administrator password"),
    "http_passwd_re": _("Confirm the new administrator password"),
    "http_username_new": _("New router administrator username"),
    "https_redirect_hint": _("Do not show this message again"),
    "wireless_ssid_0": _("Main Wi-Fi network name"),
    "wireless_key_0": _("Main Wi-Fi password"),
    "wireless_ssid_1": _("5 GHz Wi-Fi network name"),
    "wireless_key_1": _("5 GHz Wi-Fi password"),
    "wireless_ssid_MLO": _("MLO network name"),
    "wireless_key_MLO": _("MLO network password"),
    "wireless_ssid_IoT": _("IoT network name"),
    "wireless_key_IoT": _("IoT network password"),
    "wireless_checkbox": _("Separate the 2.4 GHz and 5 GHz networks"),
    "sdn_iot_checkbox": _("Skip creating an IoT network"),
    "wan_pppoe_username": _("PPPoE username"),
    "wan_pppoe_passwd": _("PPPoE password"),
    "static_ipaddr": _("Internet connection IP address"),
    "static_subnet": _("Internet connection subnet mask"),
    "static_gateway": _("Internet connection default gateway"),
    "static_dns1": _("Primary DNS server for the Internet connection"),
    "static_dns2": _("Secondary DNS server for the Internet connection"),
    "setting_profile": _("Saved router configuration file"),
    "setting_profile_dsl": _("Saved router configuration file"),
    "iptv_checkbox": _("IPTV setup"),
    "wan_dhcp_option_checkbox": _("DHCP options for the Internet connection"),
    "settingSelection": _("QoS settings type"),
    "traffic_option": _("Network traffic data type"),
    "obw": _("Upload bandwidth"),
    "radio_qos_enable": "QoS",
    "radio_ddns_enable": _("DDNS client"),
    "switch_security_update_enable": _("Automatic security updates"),
    "pptpd_ms_network": _("PPTP Network Place support"),
    "service_region": _("Alexa service region"),
    "sw_mode1_radio": _("Wireless router mode"),
    "sw_mode2_radio": _("Repeater mode"),
    "sw_mode3_radio": _("Access point (AP) mode"),
    "sw_mode4_radio": _("Media Bridge mode"),
    "sw_mode5_radio": _("AiMesh node mode"),
    "cmdMethod": _("Diagnostic command type"),
    "jstree": _("AiMesh device tree"),
}
FIELD_ROLES = frozenset((Role.EDITABLETEXT, Role.COMBOBOX, Role.CHECKBOX, Role.RADIOBUTTON))
CELL_ROLES = frozenset((Role.TABLECELL, Role.TABLECOLUMNHEADER, Role.TABLEROWHEADER))
GENERIC_ACTION_ROLES = frozenset((
    Role.UNKNOWN, Role.GROUPING, Role.SECTION, Role.TEXTFRAME, Role.PANE, Role.PARAGRAPH, Role.STATICTEXT, Role.GRAPHIC,
))
CONTAINER_TAGS = frozenset(("html", "body", "main", "nav", "form", "table", "tbody", "tr"))
FIELD_TITLE_CLASSES = frozenset(("inputTitle", "inputTitleContainer", "inputLabel"))
LIVE_STATE_CLASSES = frozenset(("switch", "icon_switch", "scheme_bg", "secureInput", "clientIcon",
                                "icon_eye", "icon_eye_close", "icon_eye_open", "subtab_item"))
PASSWORD_DIALOG = "chpass_div"
HTTPS_DIALOGS = frozenset(("http_desc_component", "popup_https_desc"))
HTTPS_HINT_ID = "https_redirect_hint"
DIALOG_NAMES = {
    "http_desc_component": _("HTTP access"),
    "popup_https_desc": _("HTTPS access"),
    PASSWORD_DIALOG: _("Change router login details"),
}
QIS_PATH = "/QIS_wizard.htm"
LOGIN_PATH = "/Main_Login.asp"
ACTIVE_DIALOGS = {
    QIS_PATH: ("popup_https_desc", "http_desc_component"),
    LOGIN_PATH: ("popup_https_desc", "http_desc_component"),
    "/Advanced_System_Content.asp": (PASSWORD_DIALOG,),
}
WIRELESS_PROFESSIONAL_PATH = "/Advanced_WAdvanced_Content.asp"
POWER_SLIDER_CLASS = "ui-slider-handle"
QIS_SUBMIT_CLASSES = frozenset(("desktop_applyBtn", "mobile_applyBtn", "mobileApply"))
CLASS_NAMES = {
    "add_btn": _("Add row"), "edit_btn": _("Edit row"), "remove_btn": _("Remove row"),
    "icon-delete": _("Remove entry"), "faq_info_icon": _("Help for this section"), "help_icon": _("Help for this section"),
    "icon-export-file": _("Export data"), "dt-input": _("Search the table"), "icon_help": _("Help for this section"),
    "icon_th_help": _("Help for this section"),
    "vpnc_help_icon": _("VPN help"),
    "icon_eye_close": _("Show password"),
    "icon_eye_open": _("Hide password"),
}
HTTP_CONTROLS = {
    "https_desc_link": _("Continue with HTTPS"),
    "access_http_link": _("Continue with HTTP"),
}
PAGE_CLASS_NAMES = {
    "/AiMesh.asp": {
        "location_dropdown_icon": _("AiMesh device location"),
        "bind": _("Bind the device to an AiMesh node"),
        "reconn": _("Reconnect device"),
    },
    "/Advanced_PortTrigger_Content.asp": {"addRule": _("Add port triggering rule")},
    "/Advanced_VPNClient_Content.asp": {"svr_list_add_icon": _("Add VPN client profile")},
    "/AdaptiveQoS_Bandwidth_Monitor.asp": {"clientIcon": _("Applications for this device")},
    "/MLO.asp": {"icon_switch": _("Multi-Link Operation (MLO)")},
    "/TrafficAnalyzer_Statistic.asp": {"clean_log": _("Clear traffic statistics")},
    "/Advanced_LAN_Content.asp": {"icon_help": _("Help with the LAN IP address")},
    "/Advanced_WAN_Content.asp": {"icon_help": _("Help with the Internet connection")},
    "/Main_Analysis_Content.asp": {"icon_help": _("Help with network analysis")},
    "/SDN.asp": {"qrcode_btn": _("Show Wi-Fi QR code"), "del_btn": _("Delete network profile")},
    QIS_PATH: HTTP_CONTROLS,
    LOGIN_PATH: HTTP_CONTROLS,
}
SDN_FIELD_NAMES = {
    "sdn_name": _("Wi-Fi network name (SSID)"),
    "sdn_pwd": _("Wi-Fi network password"),
    "wifi7_11be": _("Wi-Fi 7 mode"),
    "mlo_enabled": _("Multi-Link Operation (MLO)"),
    "schedule": _("Wi-Fi scheduling"),
}
AIMESH_CATEGORIES = {
    "client": _("AiMesh clients"),
    "network": _("AiMesh network information"),
    "manage": _("Manage AiMesh device"),
}
VIRTUAL_TAB_CLASSES = {
    QIS_PATH: ("desktop_abortBtn", "mobile_abortBtn", "mobileAbort", *sorted(QIS_SUBMIT_CLASSES), "secureInput",
               "defpass_guideline_title_container", *HTTP_CONTROLS),
    LOGIN_PATH: tuple(HTTP_CONTROLS),
    VPN_SERVER_PATH: (VPN_SWITCH_CLASS,),
    "/AiMesh.asp": ("category_bg",),
    "/AdaptiveQoS_Bandwidth_Monitor.asp": ("qos_tab", "clientIcon"),
    "/Advanced_VPNClient_Content.asp": ("svr_list_add_icon",),
    "/SDN.asp": ("profile_item_container", "item_text_container", "subtab_item", "title_cntr", "icon_switch",
                 "checkbox_option", "switch_text_item", "custom_select_container", "icon_eye", "qrcode_btn",
                 "btn_container", "del_btn"),
    "/GameDashboard.asp": ("gameImage", "switch", "scheme_bg", "schedule"),
    "/light_effect/light_effect.html": ("switch", "scheme_bg", "schedule"),
    "/Advanced_System_Content.asp": ("icon_eye_close", "icon_eye_open"),
}
VIRTUAL_TAB_IDS = {
    QIS_PATH: ("welcome_button",),
    LOGIN_PATH: ("reCaptcha",),
    "/Advanced_System_Content.asp": ("show_pass_1",),
    "/GameDashboard.asp": ("hue_bar", "default_set", "boundary_left", "boundary_right", "boost_aura"),
    "/light_effect/light_effect.html": ("hue_bar", "default_set", "boundary_left", "boundary_right"),
    VPN_SERVER_PATH: ("vpns_clientlist_add",),
    "/adGuard_DNS.asp": ("adguard_enable",),
    "/AiProtection_HomeProtection.asp": ("ark_mals_switch", "ark_adblock_switch", "ark_tracker_switch"),
}
AIMESH_SWITCH_NAMES = {
    "newob_auto": _("AiMesh node Ethernet auto setup"),
    "eap": _("Ethernet backhaul mode"),
    "led": _("System LEDs"),
    "led_night_mode": _("System LED night mode"),
    "manage_switch_led": _("LEDs on the selected AiMesh device"),
    "manage_switch_led_night_mode": _("LED night mode on the selected AiMesh device"),
}
LOG_FIELDS = {
    "/Main_LogStatus_Content.asp": _("System log"),
    "/Main_WStatus_Content.asp": _("Wi-Fi log"),
    "/Main_DHCPStatus_Content.asp": _("DHCP leases"),
    "/Main_IPV6Status_Content.asp": _("IPv6 status"),
    "/Main_RouteStatus_Content.asp": _("Routing table"),
    "/Main_IPTStatus_Content.asp": _("Port forwarding rules"),
    "/Main_ConnStatus_Content.asp": _("Network connections"),
    "/Main_Security_Change_Notification.asp": _("Security change notifications"),
    "/Main_Analysis_Content.asp": _("Network diagnostics output"),
    "/Main_Netstat_Content.asp": _("netstat output"),
}

for band_id, band_name in (("2g1", _("2.4 GHz")), ("5g1", "5 GHz")):
    FIELD_NAMES.update({
        f"{band_id}_channel_bandwidth": _("{band_name} — channel bandwidth").format(band_name=band_name),
        f"{band_id}_control_channel": _("{band_name} — control channel").format(band_name=band_name),
        f"{band_id}_extension_channel": _("{band_name} — extension channel").format(band_name=band_name),
    })
FIELD_NAMES.update({
    "2g1_acs_ch13": _("2.4 GHz — allow automatic selection of channels 12 and 13"),
    "5g1_acs_dfs": _("5 GHz — include DFS channels"),
    "5g1_bw160_enable": _("5 GHz — enable 160 MHz channel width"),
})
WIFI_CHANNEL_FIELDS = {
    "2g1_acs_ch13": "Auto select channel including channel 12, 13",
}
HELP_CLASSES = ("icon_help", "help_icon", "icon_th_help", "faq_info_icon")
ASUS_TITLE = re.compile(r"\bASUS(?:WRT)?\b", re.IGNORECASE)
ASUS_PAGE_IDS = ("modelName_top", "login_username", "welcomeTitle", "https_redirect_component")


def document_url(document):
    try:
        return document.IAccessibleObject.accValue(0)
    except (AttributeError, COMError):
        return None


def parents(obj):
    while obj is not None:
        yield obj
        obj = obj.parent


def text_label(obj):
    if obj is None:
        return ""
    return " ".join((obj.name or obj.basicText or "").split())


def known_field_label(path, element_id, style, role):
    if path == "/SDN.asp" and element_id in SDN_FIELD_NAMES:
        return SDN_FIELD_NAMES[element_id]
    if element_id in FIELD_NAMES:
        return FIELD_NAMES[element_id]
    if role == Role.EDITABLETEXT and "textarea_ssh_table" in style:
        return LOG_FIELDS.get(path)
    if not element_id and role == Role.COMBOBOX and path == "/Main_TrafficMonitor_realtime.asp":
        return _("Traffic monitoring period")
    if not element_id and not style and role == Role.CHECKBOX and path == "/Advanced_Feedback.asp":
        return _("Agree to the ASUS privacy terms")
    return None


def known_action_label(path, element_id, style):
    if path == "/SDN.asp":
        if element_id in SDN_FIELD_NAMES:
            return SDN_FIELD_NAMES[element_id]
        if "icon_eye" in style:
            return _("Hide password") if "open" in style else _("Show password")
    page_names = PAGE_CLASS_NAMES.get(path, {})
    return (ACTION_NAMES.get(element_id)
            or PAGE_ACTION_NAMES.get(path, {}).get(element_id)
            or next((page_names[name] for name in style if name in page_names), "")
            or next((CLASS_NAMES[name] for name in style if name in CLASS_NAMES), ""))


def contextual_label_scope(path, element_id, role, style):
    if path == "/Advanced_WANPort_Content.asp" and not element_id:
        if role == Role.RADIOBUTTON and "content_input_fd" in style:
            return "routing_table"
        if role == Role.EDITABLETEXT and "input_32_table" in style:
            return "watchdog_table"
    if path == "/index.asp" and role == Role.LINK and not element_id:
        return "copyDdns"
    if path == VPN_SERVER_PATH and VPN_SWITCH_CLASS in style:
        return "srv_profile_list"
    return None


def contextual_labels(scope, fields):
    if scope == "routing_table":
        matches = [field for field in fields if field["role"] == Role.RADIOBUTTON
                   and "content_input_fd" in field.get(CLASS, "").split()]
        labels = (_("Enable Dual WAN routing rules — Yes"), _("Enable Dual WAN routing rules — No"))
    elif scope == "watchdog_table":
        matches = [field for field in fields if field["role"] == Role.EDITABLETEXT
                   and "input_32_table" in field.get(CLASS, "").split()]
        # The expected-answer field is optional. The probe hostname is the first input.
        labels = (_("DNS probe hostname"), _("Expected DNS probe answer"))[:len(matches)]
    else:
        matches = [field for field in fields if field["role"] == Role.LINK and CLICK in field]
        labels = (_("Copy the DDNS hostname"),)
    if len(matches) != len(labels):
        return {}
    return {field["uniqueID"]: label for field, label in zip(matches, labels) if "uniqueID" in field}


def field_label(obj, path):
    attributes = getattr(obj, "IA2Attributes", {})
    styles = attributes.get("class", "").split()
    known = known_field_label(path, attributes.get("id"), styles, obj.role) or attributes.get("placeholder") or next(
        (CLASS_NAMES[value] for value in styles if value in CLASS_NAMES), "",
    )
    if known:
        return known
    option = ""
    if obj.role in (Role.RADIOBUTTON, Role.CHECKBOX):
        sibling = obj.next
        if sibling and sibling.role in (Role.STATICTEXT, Role.TEXTFRAME):
            option = text_label(sibling)
            if len(option) > 90:
                option = ""
    for node in islice(parents(obj), 7):
        previous = node.previous
        if previous:
            preceding = getattr(previous, "IA2Attributes", {})
            if preceding.get("tag") == "label" or FIELD_TITLE_CLASSES.intersection(preceding.get("class", "").split()):
                return text_label(previous)
        if node.role in CELL_ROLES or getattr(node, "IA2Attributes", {}).get("tag") == "td":
            label = table_label(node)
            if label:
                return f"{label} — {option}" if option and option != label else label
    return option


def table_label(cell):
    for attr in ("rowHeaderText", "columnHeaderText"):
        try:
            value = getattr(cell, attr, None)
        except (COMError, LookupError, NotImplementedError):
            continue
        if isinstance(value, str) and value.strip():
            return " ".join(value.split())
    row = cell.parent
    if row is None:
        return ""
    try:
        column = cell.columnNumber
    except (AttributeError, NotImplementedError):
        column = None
    header_row = row.previous
    if isinstance(column, int) and column > 0 and header_row and header_row.role == Role.TABLEROW:
        headers = list(islice(header_row.children, column))
        if len(headers) == column and headers[-1].role == Role.TABLECOLUMNHEADER:
            return text_label(headers[-1])
    first_cell = row.firstChild
    if first_cell and first_cell != cell and first_cell.role in (Role.TABLECOLUMNHEADER, Role.TABLEROWHEADER):
        return text_label(first_cell)
    return ""


def configured_scope(settings):
    protocols = settings["protocolMode"] or ("both" if settings["includeHttp"] else "https")
    browsers = None if settings["autoDetectBrowsers"] else tuple(settings["browsers"])
    return configured_addresses(settings), protocols, browsers


def browser_is_enabled(browser, browsers):
    return browsers is None or browser in browsers


def router_document_path(obj, addresses, protocol_mode, browsers):
    if not browser_is_enabled(obj.appModule.appName, browsers):
        return None
    path = None
    for parent in islice(parents(obj.parent), 24):
        if parent.role == Role.DOCUMENT:
            url = document_url(parent)
            if not is_router_document(url, addresses, protocol_mode):
                return None
            if path is None:
                path = urlsplit(url).path
            if ASUS_TITLE.search(parent.name or ""):
                return "/SDN.asp" if path == "/SDN/sdn.html" else path
    return None


def active_overlay_path(obj):
    return router_document_path(obj, *configured_scope(config.conf[SETTINGS]))


class LoginButton(IAccessible):
    def _get_name(self):
        return ACTION_NAMES["button"] if active_overlay_path(self) == LOGIN_PATH else super()._get_name()

    def _get_role(self):
        return Role.BUTTON if active_overlay_path(self) == LOGIN_PATH else super()._get_role()

    def _get_states(self):
        states = super()._get_states()
        return states - {State.CLICKABLE} if active_overlay_path(self) == LOGIN_PATH else states


class RouterNamedControl(IAccessible):
    def _get_name(self):
        try:
            path = active_overlay_path(self)
            if path:
                attributes = self.IA2Attributes
                identifier = attributes.get("id")
                styles = attributes.get("class", "").split()
                if self.role in FIELD_ROLES:
                    label = known_field_label(path, identifier, styles, self.role)
                else:
                    label = known_action_label(path, identifier, styles)
                if label:
                    return label
        except (COMError, AttributeError, LookupError):
            pass
        return super()._get_name()


class QisFormField(RouterNamedControl):
    pass


class TransmitPowerSlider(IAccessible):
    def _get_name(self):
        if active_overlay_path(self) == WIRELESS_PROFESSIONAL_PATH:
            return _("Wi-Fi transmit power")
        return super()._get_name()

    def _get_role(self):
        if active_overlay_path(self) == WIRELESS_PROFESSIONAL_PATH:
            return Role.SLIDER
        return super()._get_role()

    def _get_value(self):
        try:
            if active_overlay_path(self) == WIRELESS_PROFESSIONAL_PATH:
                for parent in islice(parents(self.parent), 4):
                    for child in islice(parent.children, 16):
                        if getattr(child, "IA2Attributes", {}).get("id") == "tx_power_desc":
                            return text_label(child) or super()._get_value()
        except (COMError, AttributeError, LookupError):
            pass
        return super()._get_value()


def router_overlay_class(obj, addresses, protocol_mode="both", browsers=None):
    if not isinstance(obj, IAccessible):
        return None
    try:
        attributes = obj.IA2Attributes
        element_id = attributes.get("id")
        styles = attributes.get("class", "").split()
        login = element_id == "button" and "login-btn-bg" in styles
        named_field = (element_id in FIELD_NAMES or element_id in SDN_FIELD_NAMES) and obj.role in FIELD_ROLES
        named_action = obj.role in (Role.BUTTON, Role.TAB, Role.SWITCH, Role.TOGGLEBUTTON) and (
            element_id in ACTION_NAMES or element_id in PAGE_ACTION_IDS
            or any(key in CLASS_NAMES or key == "icon_eye" for key in styles)
        )
        power_slider = POWER_SLIDER_CLASS in styles
        if not (login or named_field or named_action or power_slider):
            return None
        path = router_document_path(obj, addresses, protocol_mode, browsers)
        if login and path == LOGIN_PATH:
            return LoginButton
        if named_field and path == QIS_PATH:
            return QisFormField
        if power_slider and path == WIRELESS_PROFESSIONAL_PATH:
            return TransmitPowerSlider
        if path and (named_field or named_action):
            return RouterNamedControl
    except (COMError, AttributeError, LookupError, ValueError):
        return None
    return None


def synthetic_action(attrs, login, path):
    element_id = attrs.get(ID, "")
    if attrs["role"] in GENERIC_ACTION_ROLES and element_id.endswith(("_menu", "_tab")):
        return "link"
    if element_id == "adguard_ad_container_top" and CLICK in attrs and attrs["role"] in GENERIC_ACTION_ROLES:
        return "link"
    if element_id in ACTION_NAMES and (element_id != "button" or login):
        return "button"
    if element_id in PAGE_ACTION_NAMES.get(path, {}):
        return "button"
    if CLICK not in attrs or attrs["role"] not in GENERIC_ACTION_ROLES:
        return None
    tag = attrs.get(TAG, "").lower()
    if tag in CONTAINER_TAGS or element_id in LANDMARKS:
        return None
    styles = attrs.get(CLASS, "").split()
    if "ui-slider" in styles or element_id in HEADING_IDS or any(value in HEADING_LEVELS for value in styles):
        return None
    destination = attrs.get("IAccessible::value") or ""
    if tag == "a" and destination.startswith(("http://", "https://", "/", "#")):
        return "link"
    return "button"


def is_menu_entry(field):
    return field.get("role") == Role.LINK and field.get(ID, "").endswith(("_menu", "_tab"))


def is_transport_frame(field):
    return field.get(ID) == "hidden_frame" and field.get(TAG) == "iframe" and State.OFFSCREEN in field["states"]


def menu_spoken_name(addon_name, router_name, mode):
    if not addon_name or mode == "router":
        return router_name
    if mode == "both" and addon_name.casefold() != router_name.casefold():
        return f"{addon_name}, {router_name}"
    return addon_name


def is_game_tile(field):
    return field.get("role") == Role.BUTTON and "gameImage" in field.get(CLASS, "").split()


def control_ranges(parts, matches):
    depth = 0
    for index, part in enumerate(parts):
        if not isinstance(part, textInfos.FieldCommand):
            continue
        if part.command == "controlStart":
            if not depth:
                if not matches(part.field):
                    continue
                start, field = index, part.field
            depth += 1
        elif part.command == "controlEnd" and depth:
            depth -= 1
            if not depth:
                yield start, index, field


def text_indexes(parts, start, end):
    return [index for index in range(start, end) if isinstance(parts[index], str)]


def joined_text(parts, indexes):
    return " ".join("".join(parts[index] for index in indexes).split())


def vpn_switch_labels(parts):
    protocols = {name.casefold(): name for name in ("PPTP", "OpenVPN", "IPsec", "WireGuard")}
    switches = [part.field for part in parts if isinstance(part, textInfos.FieldCommand)
                and part.command == "controlStart"
                and VPN_SWITCH_CLASS in part.field.get(CLASS, "").split()]
    text = " ".join(part for part in parts if isinstance(part, str))
    names = tuple(dict.fromkeys(re.findall(r"\b(?:pptp|openvpn|ipsec|wireguard)\b", text.casefold())))
    if len(names) != len(switches):
        return {}
    return {
        field["uniqueID"]: _("{protocol} VPN server").format(protocol=protocols[name])
        for field, name in zip(switches, names) if "uniqueID" in field
    }


def hide_repeated_game_thumbnails(parts):
    for start, end, _ in control_ranges(parts, is_game_tile):
        tile_parts = parts[start:end]
        for image_start, image_end, image in control_ranges(tile_parts, lambda field: field.get(TAG) == "img"):
            caption = joined_text(tile_parts, text_indexes(tile_parts, image_end + 1, len(tile_parts)))
            image_text = text_indexes(tile_parts, image_start + 1, image_end)
            if caption and caption == image.get("description") and joined_text(tile_parts, image_text) == "Image":
                image["isHidden"] = True
                for index in image_text:
                    parts[start + index] = ""


class RouterTextInfo:
    def _getUnitOffsets(self, unit, offset):
        start, end = super()._getUnitOffsets(unit, offset)
        if unit != textInfos.UNIT_LINE or start == end:
            return start, end
        controller = getattr(self.obj, "asus_router_navigation", None)
        if controller is None or controller.path in (LOGIN_PATH, QIS_PATH):
            return start, end
        # Keep a complete action together when ASUSWRT splits its caption into layout lines.
        fields = [
            part.field for part in self._getFieldsInRange(start, end)
            if isinstance(part, textInfos.FieldCommand) and part.command == "controlStart"
        ]
        menu = any(field.get(ID) in MENU_LANDMARK_IDS for field in fields)
        games = controller.path == "/GameDashboard.asp" and any(field.get(ID) == "gameList" for field in fields)
        if not menu and not games:
            return start, end
        for field in fields:
            if not ((menu and is_menu_entry(field)) or (games and is_game_tile(field))):
                continue
            try:
                entry_start, entry_end = self._getOffsetsFromFieldIdentifier(
                    int(field["controlIdentifier_docHandle"]), int(field["controlIdentifier_ID"]),
                )
            except (KeyError, LookupError, ValueError):
                continue
            if entry_start <= offset < entry_end:
                return entry_start, entry_end
            if entry_end <= offset:
                start = max(start, entry_end)
            elif offset < entry_start:
                end = min(end, entry_start)
        return start, end

    def getTextWithFields(self, formatConfig=None):
        parts = super().getTextWithFields(formatConfig)
        # NVDA passes a copied dictionary to speech, and an AggregatedSection to braille.
        # Keep the underlying text and its offsets for selection and braille routing.
        controller = getattr(self.obj, "asus_router_navigation", None)
        if controller is None:
            return parts
        if not isinstance(formatConfig, dict) or formatConfig.get("extraDetail"):
            return parts
        for start, end, field in control_ranges(parts, is_menu_entry):
            indexes = text_indexes(parts, start + 1, end)
            raw_name = joined_text(parts, indexes)
            if not raw_name:
                continue
            field.pop("name", None)
            addon_name = LINK_NAMES.get(field.get(ID))
            whole_link = all(field.get(bound) in (True, "1") for bound in ("_startOfNode", "_endOfNode"))
            if addon_name and whole_link:
                name = menu_spoken_name(addon_name, raw_name, config.conf[SETTINGS]["menuNameMode"])
                if name != raw_name:
                    parts[indexes[0]] = name
                    for index in indexes[1:]:
                        parts[index] = ""
        if controller.path == "/GameDashboard.asp":
            hide_repeated_game_thumbnails(parts)
        if controller.path == "/Advanced_Wireless_Content.asp":
            for identifier, caption in WIFI_CHANNEL_FIELDS.items():
                indexes = [index for index, part in enumerate(parts) if isinstance(part, str) and caption in part]
                if indexes:
                    for index in indexes:
                        parts[index] = parts[index].replace(caption, FIELD_NAMES[identifier])
                    for part in parts:
                        if (isinstance(part, textInfos.FieldCommand) and part.command == "controlStart"
                                and part.field.get(ID) == identifier):
                            part.field.pop("name", None)
        return parts

    def _action_context(self, attrs, style):
        controller = self.obj.asus_router_navigation
        scope = contextual_label_scope(controller.path, attrs.get(ID), attrs["role"], style)
        if scope:
            name = controller.label_in_scope(scope, attrs.get("uniqueID"))
            if name:
                return name
        name = known_action_label(controller.path, attrs.get(ID), style)
        if name:
            return name
        if controller.path == "/SDN.asp" and "icon_switch" in style:
            if controller.field_inside(attrs, {"profile_list_content"}):
                return _("Network profile status")
        if "schedule" in style and controller.path in ("/GameDashboard.asp", "/light_effect/light_effect.html"):
            if controller.field_inside(attrs, {"ledg_scheme_switch"}):
                return _("Aura RGB schedule")
            if controller.field_inside(attrs, {"ledg_night_mode_switch"}):
                return _("Aura RGB night mode schedule")
        if "switch" not in style:
            return ""
        from .aura import AURA_SWITCHES

        target = controller.object_for_field(attrs)
        for parent in islice(parents(getattr(target, "parent", None)), 5):
            attributes = getattr(parent, "IA2Attributes", {})
            if controller.path == "/AiMesh.asp":
                for key in attributes.get("class", "").split():
                    if key in AIMESH_SWITCH_NAMES:
                        return AIMESH_SWITCH_NAMES[key]
            parent_id = attributes.get("id")
            if parent_id in AURA_SWITCHES:
                return AURA_SWITCHES[parent_id]
            preceding = parent.previous
            if preceding and preceding.role == Role.STATICTEXT:
                name = text_label(preceding)
                if name in ("AURA RGB", "Tryb nocny", "Night Mode"):
                    return AURA_SWITCHES["ledg_scheme_switch" if name == "AURA RGB" else "ledg_night_mode_switch"]
        return ""

    def _normalizeControlField(self, attrs):
        attrs = super()._normalizeControlField(attrs)
        controller = getattr(self.obj, "asus_router_navigation", None)
        if controller is None:
            return attrs
        element_id = attrs.get(ID, "")
        style = attrs.get(CLASS, "").split()
        role = attrs["role"]
        if (role == Role.LABEL and attrs.get(TAG) == "label" and not attrs.get("isHidden")
                and State.INVISIBLE not in attrs["states"] and controller.path in (QIS_PATH, LOGIN_PATH)
                and controller.field_inside(attrs, HTTPS_DIALOGS)
                and (CLICK in attrs or controller.field_inside(attrs, class_name="cb_text_bg"))
                and not controller.has_visible_checkbox(HTTPS_HINT_ID)):
            attrs["states"].discard(State.CLICKABLE)
            attrs.pop("name", None)
            attrs.update(role=Role.BUTTON, _asusRouterType="button", _asusRouterHttpsLabel=True)
            return attrs
        if (controller.path in ("/GameDashboard.asp", "/light_effect/light_effect.html")
                and "text" in style and controller.field_inside(attrs, {"ledg_scheme_switch"})):
            attrs["states"].discard(State.CLICKABLE)
            attrs.pop(CLICK, None)
            attrs.update(role=Role.HEADING, level="2", _asusRouterType="heading")
            return attrs
        if controller.path == WIRELESS_PROFESSIONAL_PATH and POWER_SLIDER_CLASS in style:
            attrs["role"] = Role.SLIDER
            attrs["name"] = _("Wi-Fi transmit power")
            attrs["_asusRouterType"] = "slider"
            return attrs
        if LIVE_STATE_CLASSES.intersection(style):
            current = controller.object_for_field(attrs)
            try:
                live_classes = getattr(current, "IA2Attributes", {}).get("class", "")
            except (COMError, AttributeError):
                live_classes = ""
            if live_classes:
                style = live_classes.split()
        action = synthetic_action(attrs, self.obj.router_is_login, controller.path)
        if action and controller.path == "/GameDashboard.asp" and not element_id and controller.field_inside(
            attrs, {"area_chart"},
        ):
            action = None
            attrs["states"].discard(State.CLICKABLE)
            attrs.pop(CLICK, None)
        if (role in GENERIC_ACTION_ROLES or role == Role.TABLECELL) and CLICK not in attrs:
            chart_title = chart_anchor_title(controller.path, element_id, controller.item_for_identifier)
            if chart_title:
                attrs.update(role=Role.BUTTON, name=chart_title, _asusRouterType="button", _asusRouterChart=True)
                return attrs
        if action and role not in (Role.LINK, Role.BUTTON):
            attrs["states"].discard(State.CLICKABLE)
            if action == "link":
                attrs["role"] = Role.LINK
                attrs["states"].add(State.LINKED)
                if element_id in LINK_NAMES:
                    attrs["name"] = LINK_NAMES[element_id]
            else:
                attrs["role"] = Role.BUTTON
                name = ACTION_NAMES.get(element_id) or FIELD_NAMES.get(element_id)
                if not name and not attrs.get("name"):
                    name = self._action_context(attrs, style)
                if name:
                    attrs["name"] = name
                if set(style).intersection(("switch", "icon_switch")) and set(style).intersection(("on", "off")):
                    attrs["role"] = Role.SWITCH
                    attrs["states"].add(State.CHECKABLE)
                    attrs["states"].discard(State.CHECKED)
                    if "on" in style:
                        attrs["states"].add(State.CHECKED)
                elif "scheme_bg" in style:
                    attrs["role"] = Role.TOGGLEBUTTON
                    if "active" in style:
                        attrs["states"].add(State.PRESSED)
            attrs["_asusRouterType"] = action
        elif element_id in LANDMARKS and not attrs.get("landmark"):
            attrs["landmark"], attrs["name"] = LANDMARKS[element_id]
            attrs["role"] = Role.LANDMARK
            attrs["_asusRouterType"] = "landmark"
        elif element_id in DIALOG_NAMES and role != Role.DIALOG:
            attrs["role"] = Role.DIALOG
            attrs["name"] = DIALOG_NAMES[element_id]
        elif role != Role.HEADING:
            level = HEADING_IDS.get(element_id) or next((HEADING_LEVELS[value] for value in style if value in HEADING_LEVELS), None)
            if controller.path == "/SDN.asp" and "title_text" in style and controller.field_inside(
                attrs, {"profile_list_content"},
            ):
                level = 2
            if level is not None:
                attrs["role"] = Role.HEADING
                attrs["level"] = str(level)
                attrs["_asusRouterType"] = "heading"
        if role in FIELD_ROLES:
            known = known_field_label(controller.path, element_id, style, role)
            if known and (controller.path in (QIS_PATH, "/SDN.asp") or element_id in WIFI_CHANNEL_FIELDS):
                attrs["name"] = known
            elif not (attrs.get("name") or "").strip():
                scope = contextual_label_scope(controller.path, element_id, role, style)
                label = (known or attrs.get("placeholder") or controller.label_in_scope(scope, attrs.get("uniqueID"))
                         or controller.label_for_field(attrs))
                if label:
                    attrs["name"] = label
        if role in (Role.BUTTON, Role.SWITCH, Role.TAB, Role.TOGGLEBUTTON, Role.TREEVIEW) and not attrs.get("name"):
            label = ACTION_NAMES.get(element_id) or FIELD_NAMES.get(element_id) or self._action_context(attrs, style)
            if not label and role == Role.BUTTON and attrs.get(TAG) == "input":
                label = attrs.get("IAccessible::value", "")
            if label:
                attrs["name"] = label
        if controller.path == "/SDN.asp" and "subtab_item" in style and action == "button":
            attrs["role"] = Role.TAB
            if "selected" in style:
                attrs["states"].add(State.SELECTED)
        if controller.path == "/AiMesh.asp" and "category_bg" in style and action == "button":
            label = AIMESH_CATEGORIES.get(element_id)
            if label:
                attrs["role"] = Role.TAB
                attrs["name"] = label
                target = controller.object_for_field(attrs)
                try:
                    live_style = getattr(target, "IA2Attributes", {}).get("class", "").split()
                except (AttributeError, COMError):
                    live_style = []
                if "clicked" in (live_style or style):
                    attrs["states"].add(State.SELECTED)
        if role == Role.LINK and CLICK in attrs and not attrs.get("name"):
            scope = contextual_label_scope(controller.path, element_id, role, style)
            label = controller.label_in_scope(scope, attrs.get("uniqueID"))
            if label:
                attrs["name"] = label
        if controller.path == "/AdaptiveQoS_Bandwidth_Monitor.asp" and "clientIcon" in style:
            if "opened" in style or "closed" in style:
                attrs["states"].difference_update((State.EXPANDED, State.COLLAPSED))
                attrs["states"].add(State.EXPANDED if "opened" in style else State.COLLAPSED)
        if controller.path == VPN_SERVER_PATH and VPN_SWITCH_CLASS in style and State.UNAVAILABLE not in attrs["states"]:
            enabled = visible_switch_state(self.obj, controller.object_for_field(attrs))
            if enabled is not None:
                attrs["role"] = Role.SWITCH
                attrs["states"].add(State.CHECKABLE)
                attrs["states"].discard(State.CHECKED)
                if enabled:
                    attrs["states"].add(State.CHECKED)
        if element_id == "welcome_button" or (
            self.obj.router_is_login and element_id == "button" and "login-btn-bg" in style
        ):
            attrs.pop("name", None)
        return attrs


class RouterNavigation:
    def __init__(self, buffer, scope, browser):
        self.buffer = buffer
        self.scope = scope
        self.browser = browser
        self.path = urlsplit(buffer.documentConstantIdentifier).path
        if self.path == "/SDN/sdn.html":
            self.path = "/SDN.asp"
        self.standard_text_info = buffer.TextInfo
        self.standard_nodes = buffer._iterNodesByType
        self.standard_activate = buffer._activatePosition
        self.label_cache = {}
        self.contextual_label_cache = {}
        buffer.router_is_login = self.path == LOGIN_PATH
        self.text_info = router_text_info_class(self.standard_text_info)
        buffer.TextInfo = self.text_info
        buffer._iterNodesByType = self.iter_nodes
        buffer._activatePosition = self.activate_position
        self.standard_tab = buffer._tabOverride
        buffer._tabOverride = self.tab_override
        self.standard_alternative_script = buffer.getAlternativeScript
        buffer.getAlternativeScript = self.alternative_tab_script
        ROUTER_NAVIGATIONS.add(self)

    @property
    def is_attached(self):
        return getattr(self.buffer, "asus_router_navigation", None) is self

    def detach(self):
        buffer = self.buffer
        if buffer.TextInfo is self.text_info:
            buffer.TextInfo = self.standard_text_info
        if buffer._iterNodesByType == self.iter_nodes:
            buffer._iterNodesByType = self.standard_nodes
        if buffer._activatePosition == self.activate_position:
            buffer._activatePosition = self.standard_activate
        if buffer._tabOverride == self.tab_override:
            buffer._tabOverride = self.standard_tab
        if buffer.getAlternativeScript == self.alternative_tab_script:
            buffer.getAlternativeScript = self.standard_alternative_script
        if self.is_attached:
            del buffer.asus_router_navigation
            del buffer.router_is_login
        ROUTER_NAVIGATIONS.discard(self)

    def object_for_field(self, attrs):
        try:
            return self.buffer.getNVDAObjectFromIdentifier(
                int(attrs["controlIdentifier_docHandle"]), int(attrs["controlIdentifier_ID"]),
            )
        except (COMError, AttributeError, LookupError, TypeError, ValueError):
            return None

    def field_inside(self, attrs, identifiers=(), *, class_name=None):
        try:
            obj = self.object_for_field(attrs)
            for parent in islice(parents(getattr(obj, "parent", None)), 12):
                attributes = getattr(parent, "IA2Attributes", {})
                if (attributes.get("id") in identifiers
                        or (class_name and class_name in attributes.get("class", "").split())):
                    return True
        except (AttributeError, COMError, LookupError):
            pass
        return False

    def has_visible_checkbox(self, identifier):
        try:
            item = self.item_for_identifier(identifier)
            if item:
                obj = item.obj
                return obj.role == Role.CHECKBOX and State.INVISIBLE not in obj.states
        except (AttributeError, COMError, LookupError):
            pass
        return False

    def item_for_identifier(self, identifier):
        return next(self.buffer._iterNodesByAttribs({ID: [identifier]}, "next", None, "field"), None)

    def text_for_identifier(self, identifier):
        item = self.item_for_identifier(identifier)
        try:
            return item.textInfo.text if item else ""
        except (COMError, LookupError):
            return ""

    def label_for_field(self, attrs):
        key = (attrs.get("controlIdentifier_docHandle"), attrs.get("controlIdentifier_ID"))
        if None in key:
            return ""
        if key not in self.label_cache:
            self.label_cache[key] = ""
            target = self.object_for_field(attrs)
            if target is None:
                self.label_cache.pop(key, None)
                return ""
            try:
                name = field_label(target, self.path)
            except (COMError, AttributeError, LookupError, NotImplementedError, TypeError):
                self.label_cache.pop(key, None)
                return ""
            if name:
                self.label_cache[key] = name
            else:
                self.label_cache.pop(key, None)
            return name
        return self.label_cache[key]

    def label_in_scope(self, scope, identifier):
        if not scope or identifier is None:
            return None
        if scope not in self.contextual_label_cache:
            item = next(self.buffer._iterNodesByAttribs({ID: [scope]}, "next", None, "landmark"), None)
            if item is None:
                return None
            info = item.textInfo
            original = self.standard_text_info(self.buffer, textInfos.offsets.Offsets(info._startOffset, info._endOffset))
            parts = original.getTextWithFields()
            if scope == "srv_profile_list":
                labels = vpn_switch_labels(parts)
            else:
                fields = [part.field for part in parts
                          if isinstance(part, textInfos.FieldCommand) and part.command == "controlStart"]
                labels = contextual_labels(scope, fields)
            if labels:
                self.contextual_label_cache[scope] = labels
        return self.contextual_label_cache.get(scope, {}).get(identifier)

    def _router_items(self, node_type, direction, pos):
        if node_type in ("link", "unvisitedLink"):
            # A matching container would consume the offset shared with its first link.
            attrs = [{CLICK: [VBufStorage_findMatch_notEmpty]}, {ID: list(LINK_NAMES)}]
        elif node_type in ("button", "formField"):
            identifiers = [*ACTION_NAMES, *PAGE_ACTION_NAMES.get(self.path, ())]
            if self.path in CHARTS:
                identifiers.extend(CHARTS[self.path][0])
            attrs = [{ID: identifiers}, {CLICK: [VBufStorage_findMatch_notEmpty]}]
            if self.path in (QIS_PATH, LOGIN_PATH):
                attrs.append({TAG: ["label"]})
            if node_type == "formField" and self.path == WIRELESS_PROFESSIONAL_PATH:
                attrs.append({CLASS: [VBufStorage_findMatch_word(POWER_SLIDER_CLASS)]})
        elif node_type == "landmark":
            attrs = {ID: list(LANDMARKS)}
        elif node_type == "heading" or node_type in ("heading1", "heading2"):
            attrs = [{CLASS: [VBufStorage_findMatch_word(value) for value in HEADING_LEVELS]}, {ID: list(HEADING_IDS)}]
            if self.path == "/SDN.asp":
                attrs[0][CLASS].append(VBufStorage_findMatch_word("title_text"))
            elif self.path in ("/GameDashboard.asp", "/light_effect/light_effect.html"):
                attrs[0][CLASS].append(VBufStorage_findMatch_word("text"))
        else:
            return
        for item in self.buffer._iterNodesByAttribs(attrs, direction, pos, node_type):
            try:
                field = item.textInfo._getControlFieldAttribs(*item.vbufFieldIdentifier)
            except LookupError:
                continue
            kind = field.get("_asusRouterType")
            if kind == node_type or (node_type == "formField" and kind in ("button", "slider")) or (node_type == "unvisitedLink" and kind == "link") or (
                node_type.startswith("heading") and kind == "heading" and node_type[7:] == field.get("level")
            ):
                yield item

    def iter_nodes(self, nodeType, direction="next", pos=None):
        standard = self.standard_nodes(nodeType, direction, pos)
        if not self.is_attached or direction == "up" or nodeType not in (
            "link", "unvisitedLink", "button", "formField", "heading", "heading1", "heading2", "landmark"
        ):
            return standard
        return browseMode.mergeQuickNavItemIterators((standard, self._router_items(nodeType, direction, pos)), direction)

    def tab_override(self, direction):
        if not self.is_attached:
            return self.standard_tab(direction)
        if not self.buffer.passThrough:
            caret = self.buffer.makeTextInfo(textInfos.POSITION_CARET)
            if self.tab_in_dialog(direction, caret):
                return True
            if self.tab_to_virtual_control(direction, caret):
                return True
            if self.buffer.router_is_login and direction == "next" and self.tab_to_login_button():
                return True
            if self.path != QIS_PATH:
                exit_result = self.tab_out_of_virtual_control(direction, caret)
                if exit_result is not None:
                    return exit_result
        return self.standard_tab(direction)

    def alternative_tab_script(self, gesture, original):
        if self.is_attached and self.buffer.passThrough:
            if getattr(self.buffer, "disableAutoPassThrough", False):
                key = getattr(gesture, "mainKeyName", "")
                modifiers = getattr(gesture, "modifierNames", ())
                if (original in (self.buffer.script_tab, self.buffer.script_shiftTab)
                        or (key in ("leftArrow", "rightArrow", "upArrow", "downArrow", "tab") and not modifiers)
                        or (key == "tab" and set(modifiers) == {"shift"})):
                    return self.keep_manual_focus
                return self.standard_alternative_script(gesture, original)
            if original == self.buffer.script_tab:
                return self.menu_next_tab
            if original == self.buffer.script_shiftTab:
                return self.menu_previous_tab
        return self.standard_alternative_script(gesture, original)

    def keep_manual_focus(self, gesture):
        pass

    keep_manual_focus.ignoreTreeInterceptorPassThrough = True

    def menu_next_tab(self, gesture):
        self.menu_tab_from_focus(gesture, "next")

    menu_next_tab.ignoreTreeInterceptorPassThrough = True

    def menu_previous_tab(self, gesture):
        self.menu_tab_from_focus(gesture, "previous")

    menu_previous_tab.ignoreTreeInterceptorPassThrough = True

    def menu_tab_from_focus(self, gesture, direction):
        focus = api.getFocusObject()
        if focus.treeInterceptor is self.buffer:
            try:
                caret = self.buffer.makeTextInfo(focus)
                caret.collapse()
                if self.tab_in_dialog(direction, caret):
                    return
                if self.tab_to_virtual_control(direction, caret, include_menu=focus.role not in FIELD_ROLES):
                    return
            except (COMError, AttributeError, LookupError):
                pass
        if self.buffer.router_is_login and direction == "next" and self.tab_to_login_button():
            return
        gesture.send()

    def tab_in_dialog(self, direction, caret):
        for identifier in ACTIVE_DIALOGS.get(self.path, ()):
            dialog = self.item_for_identifier(identifier)
            if dialog is None:
                continue
            try:
                dialog_field = dialog.textInfo._getControlFieldAttribs(*dialog.vbufFieldIdentifier)
                if dialog_field.get("isHidden") or State.INVISIBLE in dialog_field["states"]:
                    continue
                start = dialog.textInfo.copy()
                start.collapse()
                native = self.standard_nodes("focusable", "next", start)
                queries = [{CLICK: [VBufStorage_findMatch_notEmpty]}]
                if identifier in HTTPS_DIALOGS:
                    queries.append({TAG: ["label"]})
                actions = self.buffer._iterNodesByAttribs(queries, "next", start, "button")
                controls = {}
                for item in browseMode.mergeQuickNavItemIterators((native, actions)):
                    if item.textInfo.compareEndPoints(dialog.textInfo, "startToEnd") >= 0:
                        break
                    key = item.vbufFieldIdentifier
                    field = item.textInfo._getControlFieldAttribs(*key)
                    if field.get("isHidden") or field["states"].intersection({State.UNAVAILABLE, State.INVISIBLE}):
                        continue
                    if (field["role"] in FIELD_ROLES | {Role.BUTTON, Role.LINK}
                            and (State.FOCUSABLE in field["states"] or field.get("_asusRouterType") == "button")):
                        controls.setdefault(key, (item, State.FOCUSABLE in field["states"]))
                if not controls:
                    continue
                candidates = list(controls.values())
                if direction == "previous":
                    candidates.reverse()
                if caret.compareEndPoints(dialog.textInfo, "startToStart") < 0 or caret.compareEndPoints(
                        dialog.textInfo, "startToEnd") >= 0:
                    target, focusable = candidates[0]
                else:
                    target, focusable = next((
                        (item, native) for item, native in candidates
                        if item.textInfo.compareEndPoints(caret, "startToStart") * (1 if direction == "next" else -1) > 0
                    ), candidates[0])
                if focusable:
                    self.focus_native_item(target)
                else:
                    target.moveTo()
                    target.report()
                return True
            except (AttributeError, COMError, LookupError):
                continue
        return False

    def is_virtual_tab_control(self, field):
        if field.get("_asusRouterType") != "button":
            return False
        if (field.get("_asusRouterChart") or field.get(ID) in VIRTUAL_TAB_IDS.get(self.path, ())
                or field.get(ID) in PAGE_ACTION_NAMES.get(self.path, {})):
            return True
        styles = field.get(CLASS, "").split()
        if self.path not in (QIS_PATH, LOGIN_PATH) and any(style in HELP_CLASSES for style in styles):
            return True
        return (
            any(style in VIRTUAL_TAB_CLASSES.get(self.path, ()) for style in styles)
            and (self.path != "/AiMesh.asp" or field.get(ID) in AIMESH_CATEGORIES)
        )

    def tab_to_virtual_control(self, direction, caret, include_menu=True):
        if not self.is_attached:
            return False
        include_menu = include_menu and self.path not in (QIS_PATH, LOGIN_PATH)
        styles = VIRTUAL_TAB_CLASSES.get(self.path, ())
        if self.path not in (QIS_PATH, LOGIN_PATH):
            styles += HELP_CLASSES
        identifiers = (*VIRTUAL_TAB_IDS.get(self.path, ()), *PAGE_ACTION_NAMES.get(self.path, ()))
        if self.path in CHARTS:
            identifiers += CHARTS[self.path][0]
        queries = []
        if styles:
            queries.append({CLASS: [VBufStorage_findMatch_word(style) for style in styles]})
        if identifiers:
            queries.append({ID: list(identifiers)})
        if not queries and not include_menu:
            return False
        current = caret.copy()
        current.expand(textInfos.UNIT_CHARACTER)
        native = self.next_native_tab(direction, caret)
        candidates = self._router_items("link", direction, caret) if include_menu else iter(())
        if queries:
            controls = self.buffer._iterNodesByAttribs(queries, direction, caret, "button")
            candidates = browseMode.mergeQuickNavItemIterators((candidates, controls), direction)
        for item in candidates:
            if native is not None and not (item < native if direction == "next" else native < item):
                break
            if item.textInfo.isOverlapping(current):
                continue
            try:
                field = item.textInfo._getControlFieldAttribs(*item.vbufFieldIdentifier)
                if field.get("isHidden") or State.UNAVAILABLE in field["states"]:
                    continue
                is_virtual_control = self.is_virtual_tab_control(field) or (is_menu_entry(field) and any(
                    isinstance(part, textInfos.FieldCommand)
                    and part.command == "controlStart"
                    and part.field.get(ID) in MENU_LANDMARK_IDS
                    for part in item.textInfo.getTextWithFields()
                ))
            except (COMError, LookupError):
                continue
            if is_virtual_control:
                item.moveTo()
                item.report()
                return True
        return False

    def next_native_tab(self, direction, caret):
        return next((
            item for item in self.standard_nodes("focusable", direction, caret)
            if not self.is_empty_transport_frame(item)
        ), None)

    def is_empty_transport_frame(self, item):
        try:
            info = item.textInfo
            field = info._getControlFieldAttribs(*item.vbufFieldIdentifier)
            if is_transport_frame(field):
                return info.text.strip() in ("", "about:blank")
            # Reverse lookup can return the nested document at the same offset as its iframe.
            if field["role"] == Role.DOCUMENT and State.OFFSCREEN in field["states"]:
                return info.text.strip() == "about:blank" and any(
                    isinstance(part, textInfos.FieldCommand)
                    and part.command == "controlStart"
                    and is_transport_frame(part.field)
                    for part in info.getTextWithFields()
                )
        except (AttributeError, COMError, LookupError):
            pass
        return False

    def tab_out_of_virtual_control(self, direction, caret):
        point = caret.copy()
        point.expand(textInfos.UNIT_CHARACTER)
        fields = [
            part.field for part in point.getTextWithFields()
            if isinstance(part, textInfos.FieldCommand) and part.command == "controlStart"
        ]
        in_menu = any(is_menu_entry(field) for field in fields) and any(
            field.get(ID) in MENU_LANDMARK_IDS for field in fields
        )
        if not in_menu and not any(self.is_virtual_tab_control(field) for field in fields):
            return None
        focus = api.getFocusObject()
        try:
            native = self.next_native_tab(direction, caret)
            if native is not None:
                self.focus_native_item(native)
                return True
            relative = self.buffer.makeTextInfo(focus).compareEndPoints(caret, "startToStart")
            if (relative < 0 and direction == "next") or (relative > 0 and direction == "previous"):
                # Native Tab leaves the document when no verified control remains.
                import wx

                wx.CallLater(110, self.skip_transport_tab, direction)
            return False
        except (AttributeError, COMError, LookupError):
            return None

    def focus_native_item(self, item):
        obj = item.obj
        if obj != api.getFocusObject():
            obj.setFocus()
            return
        # A virtual button can move the caret without moving the browser's focus.
        caret = item.textInfo.copy()
        caret.collapse()
        self.buffer._set_selection(caret, reason=OutputReason.FOCUS)
        if self.buffer.passThrough:
            obj.event_gainFocus()
        else:
            item.report()

    def skip_transport_tab(self, direction):
        if not self.is_attached:
            return
        focus = api.getFocusObject()
        if focus.treeInterceptor is not self.buffer or focus.role != Role.DOCUMENT or document_url(focus) != "about:blank":
            return
        if any(
            getattr(parent, "IA2Attributes", {}).get("id") == "hidden_frame"
            and State.OFFSCREEN in parent.states
            for parent in islice(parents(focus.parent), 3)
        ):
            from keyboardHandler import KeyboardInputGesture

            KeyboardInputGesture.fromName("tab" if direction == "next" else "shift+tab").send()

    def tab_to_login_button(self):
        if not self.is_attached:
            return False
        focus = api.getFocusObject()
        if focus.treeInterceptor is not self.buffer or focus.role != Role.EDITABLETEXT:
            return False
        try:
            if State.PROTECTED not in focus.states and focus.IA2Attributes.get("id") != "captcha_text":
                return False
            start = self.buffer.makeTextInfo(focus)
            if not self.buffer.passThrough:
                caret = self.buffer.makeTextInfo(textInfos.POSITION_CARET)
                caret.expand(textInfos.UNIT_CHARACTER)
                if not start.isOverlapping(caret):
                    return False
            start.collapse()
            button = next(self.buffer._iterNodesByAttribs({ID: ["button"]}, "next", start, "button"), None)
            if button is None:
                return False
            field = button.textInfo._getControlFieldAttribs(*button.vbufFieldIdentifier)
            if field.get("_asusRouterType") != "button" or State.UNAVAILABLE in field["states"]:
                return False
            native = next(self.standard_nodes("focusable", "next", start), None)
            if native is not None and not button < native:
                return False
        except (COMError, AttributeError, LookupError):
            return False
        button.moveTo()
        button.report()
        return True

    def report_qis_validation(self):
        if not self.is_attached or api.getFocusObject().treeInterceptor is not self.buffer or not self.buffer.isReady:
            return
        matches = self.buffer._iterNodesByAttribs(
            {CLASS: [VBufStorage_findMatch_word("hint")]}, "next", None, "formField",
        )
        messages = dict.fromkeys(" ".join(item.textInfo.text.split()) for item in islice(matches, 8))
        message = " ".join(text for text in messages if text)
        if message:
            import ui

            ui.message(message)

    def activate_position(self, obj=None, info=None):
        if not self.is_attached:
            return self.standard_activate(obj=obj, info=info)
        probe = info.copy() if info is not None else self.buffer.makeTextInfo(textInfos.POSITION_CARET)
        probe.collapse()
        probe.expand(textInfos.UNIT_CHARACTER)
        for field in reversed(probe.getTextWithFields()):
            if not isinstance(field, textInfos.FieldCommand) or field.command != "controlStart":
                continue
            attrs = field.field
            if attrs.get("_asusRouterType") not in ("link", "button"):
                continue
            if State.UNAVAILABLE not in attrs["states"]:
                if attrs.get("_asusRouterChart"):
                    import wx

                    wx.CallAfter(show_chart, self)
                    return
                candidate = self.object_for_field(attrs)
                if candidate is not None:
                    if attrs.get("_asusRouterHttpsLabel") and CLICK not in attrs:
                        self.click_visible_label(candidate)
                    elif attrs.get(ID) == "hue_bar":
                        import wx
                        from .aura import show_hue_dialog

                        wx.CallAfter(show_hue_dialog, self.buffer, candidate)
                    else:
                        self.buffer._activateNVDAObject(candidate)
                        if self.path == QIS_PATH and QIS_SUBMIT_CLASSES.intersection(attrs.get(CLASS, "").split()):
                            import wx

                            wx.CallLater(350, self.report_qis_validation)
            return
        self.standard_activate(obj=obj, info=info)

    def click_visible_label(self, label):
        if api.getFocusObject().treeInterceptor is not self.buffer:
            return
        import mouseHandler
        import winUser

        try:
            bounds = label.location
            if not bounds or bounds.width <= 0 or bounds.height <= 0:
                return
            x, y = bounds.center
            hit = api.getDesktopObject().objectFromPoint(x, y)
            if not any(node == label for node in islice(parents(hit), 12)):
                return
            previous = winUser.getCursorPos()
            try:
                winUser.setCursorPos(x, y)
                mouseHandler.doPrimaryClick()
            finally:
                winUser.setCursorPos(*previous)
        except (AttributeError, COMError, RuntimeError, TypeError):
            pass


@lru_cache(maxsize=2)
def router_text_info_class(base):
    class RouterTextInfoForBrowser(RouterTextInfo, base):
        pass

    return RouterTextInfoForBrowser


def update_focused_document(obj, addresses, protocol_mode="both", browsers=None):
    buffer = obj.treeInterceptor
    if not isinstance(buffer, Gecko_ia2):
        return
    controller = getattr(buffer, "asus_router_navigation", None)
    browser = obj.appModule.appName
    scope = (addresses, protocol_mode, browsers)
    if controller is None or controller.scope != scope:
        if not browser_is_enabled(browser, browsers) or not is_router_document(
            buffer.documentConstantIdentifier, addresses, protocol_mode,
        ):
            if controller is not None:
                controller.detach()
            return
        if controller is None:
            branded_title = ASUS_TITLE.search(buffer.rootNVDAObject.name or "")
            if not branded_title and (
                not buffer.isReady or next(buffer._iterNodesByAttribs(
                    {ID: list(ASUS_PAGE_IDS)}, "next", None, "field",
                ), None) is None
            ):
                return
            controller = buffer.asus_router_navigation = RouterNavigation(buffer, scope, browser)
            log.info("ASUS Router Access enabled in %s", browser)
        else:
            controller.scope = scope
    if obj.role not in FIELD_ROLES or (obj.name or "").strip():
        return
    try:
        label = field_label(obj, controller.path)
        attributes = getattr(obj, "IA2Attributes", {})
        scope = contextual_label_scope(controller.path, attributes.get("id"), obj.role,
                                       attributes.get("class", "").split())
        if scope:
            handle, identifier = buffer.getIdentifierFromNVDAObject(obj)
            label = controller.label_in_scope(scope, (str(handle), str(identifier))) or label
    except (COMError, AttributeError, LookupError, NotImplementedError):
        return
    if label:
        obj.name = label


def detach_router_documents(addresses=None, protocol_mode="both", browsers=None):
    for controller in tuple(ROUTER_NAVIGATIONS):
        if (addresses is None or not browser_is_enabled(controller.browser, browsers)
                or not is_router_document(controller.buffer.documentConstantIdentifier, addresses, protocol_mode)):
            controller.detach()

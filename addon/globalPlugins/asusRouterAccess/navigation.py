from functools import lru_cache
from itertools import islice
from urllib.parse import urlsplit

import api
import browseMode
from comtypes import COMError
from controlTypes import Role, State
from logHandler import log
from NVDAObjects.IAccessible import IAccessible
import textInfos
from virtualBuffers import VBufStorage_findMatch_notEmpty, VBufStorage_findMatch_word
from virtualBuffers.gecko_ia2 import Gecko_ia2

from .address import is_router_document


ID = "IAccessible2::attribute_id"
CLASS = "IAccessible2::attribute_class"
TAG = "IAccessible2::attribute_tag"
CLICK = "IAccessibleAction_click"
HEADING_LEVELS = {
    "formfonttitle": 1, "login-title-desc": 1, "pageTitle": 1, "titleMain": 1,
    "menu_Split": 2, "rog-title": 2, "formfontsubtitle": 2, "profile_setting_title": 2,
}
HEADING_IDS = {"welcomeTitle": 1}
LANDMARKS = {
    "mainMenu": ("navigation", "Menu routera"),
    "tabMenu": ("navigation", "Zakładki ustawień"),
    "FormTitle": ("main", None),
}
LINK_NAMES = {
    "Advanced_Wireless_Content_menu": "Wi-Fi",
    "Advanced_BasicFirewall_Content_menu": "Zapora sieciowa",
    "QIS_wizard_menu": "Szybka konfiguracja Internetu",
    "SDN_menu": "Sieci i profile",
}
ACTION_NAMES = {
    "button": "Zaloguj się",
    "bottom_help_FAQ_icon": "Szukaj w pomocy ASUS",
    "vpns_clientlist_add": "Dodaj konto użytkownika VPN",
    "iconInternet": "Szczegóły połączenia internetowego",
    "iconRouter": "Szczegóły routera",
    "iconClient": "Lista urządzeń w sieci",
    "iconAMesh": "Szczegóły AiMesh",
    "hue_bar": "Wybierz kolor Aura RGB",
    "default_set": "Przywróć domyślny kolor Aura RGB",
    "boundary_left": "Poprzednie efekty Aura RGB",
    "boundary_right": "Następne efekty Aura RGB",
    "welcome_button": "Utwórz nową sieć",
    "function_help": "Pomoc tej sekcji",
    "connect_status": "Stan połączenia internetowego",
    "reboot_status": "Szczegóły stanu routera",
    "ark_mals_chart": "Wykres złośliwych witryn",
    "ad_radio_dualwan_enable": "Podwójna sieć WAN",
    "radio_wps_enable": "WPS",
    "radio_VTS_enable": "Przekierowanie portów",
    "radio_IG_enable": "Instant Guard",
    "switch_webs_update_enable": "Automatyczna aktualizacja oprogramowania",
}
FIELD_NAMES = {
    "login_username": "Nazwa użytkownika",
    "login_passwd": "Hasło",
    "captcha_text": "Kod z obrazka",
    "lan_ipaddr": "Adres IP routera w sieci LAN",
    "wan_proto_menu": "Typ połączenia WAN",
    "dns_priv_override": "Zastępowanie ustawień prywatności DNS",
    "dnspriv_enable": "Protokół prywatności DNS",
    "tmp_dhcp_clientid_type": "Typ identyfikatora klienta DHCP",
    "FAQ_input": "Szukaj w pomocy ASUS",
    "game_priority_enable": "Priorytet ruchu gier",
    "scale_unit": "Skala wykresu",
    "datepicker": "Data",
    "duration_option": "Okres raportu",
    "traffic_unit": "Jednostka ruchu",
    "client_option": "Urządzenie",
    "pptpd_clientlist_username": "Nazwa użytkownika VPN",
    "pptpd_clientlist_password": "Hasło użytkownika VPN",
    "pptpd_sr_ipaddr": "Adres IP sieci dla trasy VPN",
    "pptpd_sr_netmask": "Maska podsieci dla trasy VPN",
    "ark_mals_switch": "Blokowanie złośliwych witryn",
    "ark_adblock_switch": "Blokowanie reklam",
    "ark_tracker_switch": "Blokowanie elementów śledzących",
    "radio_web_restrict_enable": "Filtrowanie stron i aplikacji",
    "radio_ParentControl_enable": "Kontrola rodzicielska",
    "radio_block_all": "Wstrzymaj dostęp do Internetu",
    "adguard_enable": "AdGuard DNS",
    "apps_analysis_enable": "Analiza aplikacji",
    "traffic_analysis_enable": "Analiza ruchu sieciowego",
    "daterange": "Zakres dat",
    "daterange_input": "Zakres dat",
    "ark_mals-tab": "Złośliwe witryny",
    "ark_adblock-tab": "Reklamy",
    "ark_tracker-tab": "Elementy śledzące",
    "msglength": "Treść wiadomości do ASUS",
    "gen_tarball_id": "Wygeneruj archiwum diagnostyczne",
    "attach_syslog_id": "Dołącz log systemowy",
    "attach_cfgfile_id": "Dołącz konfigurację routera",
    "attach_wlanlog_id": "Dołącz log Wi-Fi",
    "http_username": "Nazwa administratora routera",
    "http_passwd": "Hasło administratora routera",
    "http_passwd_confirm": "Powtórz hasło administratora",
    "wireless_ssid_0": "Nazwa głównej sieci Wi-Fi",
    "wireless_key_0": "Hasło głównej sieci Wi-Fi",
    "wireless_ssid_IoT": "Nazwa sieci IoT",
    "wireless_key_IoT": "Hasło sieci IoT",
    "wireless_checkbox": "Rozdziel sieci 2,4 GHz i 5 GHz",
    "sdn_iot_checkbox": "Pomiń tworzenie sieci IoT",
    "wan_pppoe_username": "Nazwa użytkownika PPPoE",
    "wan_pppoe_passwd": "Hasło PPPoE",
    "static_ipaddr": "Adres IP połączenia internetowego",
    "static_subnet": "Maska podsieci połączenia internetowego",
    "static_gateway": "Brama domyślna połączenia internetowego",
    "static_dns1": "Pierwszy serwer DNS połączenia internetowego",
    "static_dns2": "Drugi serwer DNS połączenia internetowego",
    "setting_profile": "Plik zapisanej konfiguracji routera",
    "setting_profile_dsl": "Plik zapisanej konfiguracji routera",
    "iptv_checkbox": "Konfiguracja IPTV",
    "wan_dhcp_option_checkbox": "Opcje DHCP połączenia internetowego",
    "settingSelection": "Rodzaj ustawień QoS",
    "traffic_option": "Rodzaj danych o ruchu sieciowym",
    "obw": "Przepustowość wysyłania",
    "radio_qos_enable": "QoS",
    "radio_ddns_enable": "Klient DDNS",
    "switch_security_update_enable": "Automatyczna aktualizacja zabezpieczeń",
    "pptpd_ms_network": "Sąsiedztwo sieciowe PPTP",
    "service_region": "Region usługi Alexa",
    "sw_mode1_radio": "Tryb routera bezprzewodowego",
    "sw_mode2_radio": "Tryb powtarzacza",
    "sw_mode3_radio": "Tryb punktu dostępowego (AP)",
    "sw_mode4_radio": "Tryb Media Bridge",
    "sw_mode5_radio": "Tryb węzła AiMesh",
    "cmdMethod": "Rodzaj polecenia diagnostycznego",
    "jstree": "Drzewo urządzeń AiMesh",
}
FIELD_ROLES = frozenset((Role.EDITABLETEXT, Role.COMBOBOX, Role.CHECKBOX, Role.RADIOBUTTON))
CELL_ROLES = frozenset((Role.TABLECELL, Role.TABLECOLUMNHEADER, Role.TABLEROWHEADER))
GENERIC_ACTION_ROLES = frozenset((
    Role.UNKNOWN, Role.GROUPING, Role.SECTION, Role.TEXTFRAME, Role.PANE, Role.PARAGRAPH, Role.STATICTEXT, Role.GRAPHIC,
))
CONTAINER_TAGS = frozenset(("html", "body", "main", "nav", "form", "table", "tbody", "tr"))
FIELD_TITLE_CLASSES = frozenset(("inputTitle", "inputTitleContainer", "inputLabel"))
LIVE_STATE_CLASSES = frozenset(("switch", "icon_switch", "scheme_bg", "secureInput"))
DIALOG_NAMES = {"http_desc_component": "Dostęp przez HTTP", "popup_https_desc": "Dostęp przez HTTPS"}
QIS_PATH = "/QIS_wizard.htm"
LOGIN_BACKGROUND_FRAMES = frozenset(("hidden_frame", "dmRedirection"))
QIS_SUBMIT_CLASSES = frozenset(("desktop_applyBtn", "mobile_applyBtn", "mobileApply"))
CLASS_NAMES = {
    "add_btn": "Dodaj wiersz", "edit_btn": "Edytuj wiersz", "remove_btn": "Usuń wiersz",
    "icon-delete": "Usuń wpis", "faq_info_icon": "Pomoc tej sekcji", "help_icon": "Pomoc tej sekcji",
    "icon-export-file": "Eksportuj dane", "dt-input": "Szukaj w tabeli", "icon_help": "Pomoc tej sekcji",
    "icon_th_help": "Pomoc tej sekcji",
    "vpnc_help_icon": "Pomoc dotycząca VPN",
}
PAGE_CLASS_NAMES = {
    "/AiMesh.asp": {
        "location_dropdown_icon": "Lokalizacja urządzenia AiMesh",
        "bind": "Przypisz urządzenie do węzła AiMesh",
        "reconn": "Połącz urządzenie ponownie",
    },
    "/Advanced_PortTrigger_Content.asp": {"addRule": "Dodaj regułę wyzwalania portów"},
    "/Advanced_VPNClient_Content.asp": {"svr_list_add_icon": "Dodaj profil klienta VPN"},
    "/TrafficAnalyzer_Statistic.asp": {"clean_log": "Wyczyść statystyki ruchu"},
    QIS_PATH: {"icon_eye_close": "Pokaż hasło", "icon_eye_open": "Ukryj hasło"},
}
AIMESH_SWITCH_NAMES = {
    "newob_auto": "Automatyczna konfiguracja Ethernet węzłów AiMesh",
    "eap": "Tryb sieci Ethernet zaplecza",
    "led": "Diody LED systemu",
    "led_night_mode": "Tryb nocny diod LED systemu",
    "manage_switch_led": "Diody LED wybranego urządzenia AiMesh",
    "manage_switch_led_night_mode": "Tryb nocny diod LED wybranego urządzenia AiMesh",
}
LOG_FIELDS = {
    "/Main_LogStatus_Content.asp": "Dziennik systemowy",
    "/Main_WStatus_Content.asp": "Dziennik Wi-Fi",
    "/Main_DHCPStatus_Content.asp": "Dzierżawy DHCP",
    "/Main_IPV6Status_Content.asp": "Stan IPv6",
    "/Main_RouteStatus_Content.asp": "Tablica routingu",
    "/Main_IPTStatus_Content.asp": "Przekierowania portów",
    "/Main_ConnStatus_Content.asp": "Połączenia sieciowe",
    "/Main_Security_Change_Notification.asp": "Powiadomienia o zmianach bezpieczeństwa",
    "/Main_Netstat_Content.asp": "Wynik polecenia netstat",
}

for band_id, band_name in (("2g1", "2,4 GHz"), ("5g1", "5 GHz")):
    FIELD_NAMES.update({
        f"{band_id}_channel_bandwidth": f"{band_name} — szerokość kanału",
        f"{band_id}_control_channel": f"{band_name} — kanał sterujący",
        f"{band_id}_extension_channel": f"{band_name} — kanał rozszerzający",
    })
FIELD_NAMES.update({
    "2g1_acs_ch13": "2,4 GHz — uwzględnij kanał 13",
    "5g1_acs_dfs": "5 GHz — uwzględnij kanały DFS",
    "5g1_bw160_enable": "5 GHz — włącz szerokość 160 MHz",
})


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
    if element_id in FIELD_NAMES:
        return FIELD_NAMES[element_id]
    if role == Role.EDITABLETEXT and "textarea_ssh_table" in style:
        return LOG_FIELDS.get(path)
    if not element_id and role == Role.COMBOBOX and path == "/Main_TrafficMonitor_realtime.asp":
        return "Okres monitorowania ruchu"
    if not element_id and not style and role == Role.CHECKBOX and path == "/Advanced_Feedback.asp":
        return "Zgoda na warunki prywatności ASUS"
    return None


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
        if (path == "/Advanced_WANPort_Content.asp" and obj.role == Role.RADIOBUTTON
                and "content_input_fd" in styles):
            for parent in islice(parents(obj.parent), 7):
                if getattr(parent, "IA2Attributes", {}).get("id") == "routing_table":
                    answer = option.casefold().rstrip(".")
                    if answer in ("tak", "yes") or sibling and sibling.role == Role.RADIOBUTTON:
                        return "Włącz reguły routingu Dual WAN — Tak"
                    if answer in ("nie", "no"):
                        return "Włącz reguły routingu Dual WAN — Nie"
                    earlier = obj.previous
                    if earlier and earlier.role in (Role.STATICTEXT, Role.TEXTFRAME):
                        earlier = earlier.previous
                    if earlier and earlier.role == Role.RADIOBUTTON:
                        return "Włącz reguły routingu Dual WAN — Nie"
                    break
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


def in_login(document):
    return (document_url(document) or "").partition("?")[0].endswith("/Main_Login.asp")


class LoginButton(IAccessible):
    def _get_name(self):
        return ACTION_NAMES["button"]

    def _get_role(self):
        return Role.BUTTON

    def _get_states(self):
        return super()._get_states() - {State.CLICKABLE}


class QisFormField(IAccessible):
    def _get_name(self):
        return FIELD_NAMES.get(self.IA2Attributes.get("id")) or super()._get_name()


def router_overlay_class(obj, configured_address):
    if not isinstance(obj, IAccessible) or obj.appModule.appName not in ("chrome", "firefox", "msedge"):
        return None
    try:
        attributes = obj.IA2Attributes
        element_id = attributes.get("id")
        login = element_id == "button" and "login-btn-bg" in attributes.get("class", "").split()
        qis_field = element_id in FIELD_NAMES and obj.role in FIELD_ROLES
        if not login and not qis_field:
            return None
        for parent in islice(parents(obj.parent), 12):
            if parent.role == Role.DOCUMENT:
                url = document_url(parent)
                if not is_router_document(url, configured_address):
                    return None
                path = urlsplit(url).path
                if login and path == "/Main_Login.asp":
                    return LoginButton
                if qis_field and path == QIS_PATH:
                    return QisFormField
                return None
    except (COMError, AttributeError, LookupError, ValueError):
        return None
    return None


def synthetic_action(attrs, login):
    element_id = attrs.get(ID, "")
    if element_id.endswith(("_menu", "_tab")):
        return "link"
    if element_id in ACTION_NAMES and (element_id != "button" or login):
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


class RouterTextInfo:
    def __init__(self, obj, position):
        super().__init__(obj, position)
        if position == textInfos.POSITION_FIRST and obj.router_is_login:
            for _ in LOGIN_BACKGROUND_FRAMES:
                line = self.copy()
                line.expand(textInfos.UNIT_LINE)
                if line.text.strip() != "about:blank" or not any(
                    isinstance(part, textInfos.FieldCommand)
                    and part.command == "controlStart"
                    and self.is_login_background_frame(part.field)
                    for part in line.getTextWithFields()
                ):
                    break
                if not self.move(textInfos.UNIT_LINE, 1):
                    break

    @staticmethod
    def is_login_background_frame(field):
        return (
            field.get(ID) in LOGIN_BACKGROUND_FRAMES
            and field.get(TAG) == "iframe"
            and State.OFFSCREEN in field["states"]
        )

    def getTextWithFields(self, formatConfig=None):
        parts = super().getTextWithFields(formatConfig)
        if not self.obj.router_is_login:
            return parts

        result = []
        background = []
        for part in parts:
            if isinstance(part, textInfos.FieldCommand):
                if part.command == "controlStart":
                    field = part.field
                    in_background_frame = bool(background and background[-1]) or self.is_login_background_frame(field)
                    background.append(in_background_frame)
                    if in_background_frame and field.get("name") == "about:blank":
                        field.pop("name")
                elif part.command == "controlEnd" and background:
                    background.pop()
            elif background and background[-1] and part.strip() == "about:blank":
                continue
            result.append(part)
        return result

    def _action_context(self, attrs, style):
        controller = self.obj.asus_router_navigation
        page_classes = PAGE_CLASS_NAMES.get(controller.path, {})
        if controller.path == "/AiMesh.asp" and attrs.get(ID) == "manage":
            return "Zarządzanie urządzeniem AiMesh"
        for key in style:
            name = page_classes.get(key) or CLASS_NAMES.get(key)
            if name:
                return name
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
        element_id = attrs.get(ID, "")
        style = attrs.get(CLASS, "").split()
        if LIVE_STATE_CLASSES.intersection(style):
            controller = self.obj.asus_router_navigation
            current = controller.object_for_field(attrs)
            try:
                live_classes = getattr(current, "IA2Attributes", {}).get("class", "")
            except (COMError, AttributeError):
                live_classes = ""
            if live_classes:
                style = live_classes.split()
        action = synthetic_action(attrs, self.obj.router_is_login)
        role = attrs["role"]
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
            if level is not None:
                attrs["role"] = Role.HEADING
                attrs["level"] = str(level)
                attrs["_asusRouterType"] = "heading"
        if role in FIELD_ROLES:
            controller = self.obj.asus_router_navigation
            known = known_field_label(controller.path, element_id, style, role)
            if controller.path == QIS_PATH and known:
                attrs["name"] = known
            elif not (attrs.get("name") or "").strip():
                label = known or attrs.get("placeholder") or controller.label_for_field(attrs)
                if label:
                    attrs["name"] = label
        if role in (Role.BUTTON, Role.SWITCH, Role.TAB, Role.TOGGLEBUTTON, Role.TREEVIEW) and not attrs.get("name"):
            label = ACTION_NAMES.get(element_id) or FIELD_NAMES.get(element_id) or self._action_context(attrs, style)
            if label:
                attrs["name"] = label
        if element_id == "welcome_button" or (
            self.obj.router_is_login and element_id == "button" and "login-btn-bg" in style
        ):
            attrs.pop("name", None)
        return attrs


class RouterNavigation:
    def __init__(self, buffer):
        self.buffer = buffer
        self.path = urlsplit(buffer.documentConstantIdentifier).path
        self.standard_nodes = buffer._iterNodesByType
        self.standard_activate = buffer._activatePosition
        self.label_cache = {}
        buffer.router_is_login = in_login(buffer.rootNVDAObject)
        buffer.TextInfo = router_text_info_class(buffer.TextInfo)
        buffer._iterNodesByType = self.iter_nodes
        buffer._activatePosition = self.activate_position
        if buffer.router_is_login:
            self.standard_tab = buffer._tabOverride
            buffer._tabOverride = self.login_tab_override
            self.standard_alternative_script = buffer.getAlternativeScript
            buffer.getAlternativeScript = self.alternative_login_script

    def object_for_field(self, attrs):
        try:
            return self.buffer.getNVDAObjectFromIdentifier(
                int(attrs["controlIdentifier_docHandle"]), int(attrs["controlIdentifier_ID"]),
            )
        except (COMError, AttributeError, LookupError, TypeError, ValueError):
            return None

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

    def _router_items(self, node_type, direction, pos):
        if node_type in ("link", "unvisitedLink", "button", "formField"):
            attrs = [{ID: [VBufStorage_findMatch_notEmpty]}, {CLICK: [VBufStorage_findMatch_notEmpty]}]
        elif node_type == "landmark":
            attrs = {ID: list(LANDMARKS)}
        elif node_type == "heading" or node_type in ("heading1", "heading2"):
            attrs = [{CLASS: [VBufStorage_findMatch_word(value) for value in HEADING_LEVELS]}, {ID: list(HEADING_IDS)}]
        else:
            return
        for item in self.buffer._iterNodesByAttribs(attrs, direction, pos, node_type):
            try:
                field = item.textInfo._getControlFieldAttribs(*item.vbufFieldIdentifier)
            except LookupError:
                continue
            kind = field.get("_asusRouterType")
            if kind == node_type or (node_type == "formField" and kind == "button") or (node_type == "unvisitedLink" and kind == "link") or (
                node_type.startswith("heading") and kind == "heading" and node_type[7:] == field.get("level")
            ):
                yield item

    def iter_nodes(self, nodeType, direction="next", pos=None):
        standard = self.standard_nodes(nodeType, direction, pos)
        if direction == "up" or nodeType not in (
            "link", "unvisitedLink", "button", "formField", "heading", "heading1", "heading2", "landmark"
        ):
            return standard
        return browseMode.mergeQuickNavItemIterators((standard, self._router_items(nodeType, direction, pos)), direction)

    def login_tab_override(self, direction):
        if direction == "next" and self.tab_to_login_button():
            return True
        return self.standard_tab(direction)

    def alternative_login_script(self, gesture, original):
        if self.buffer.passThrough and original == self.buffer.script_tab:
            return self.login_tab
        return self.standard_alternative_script(gesture, original)

    def login_tab(self, gesture):
        if not self.tab_to_login_button():
            gesture.send()

    login_tab.ignoreTreeInterceptorPassThrough = True

    def tab_to_login_button(self):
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
        if api.getFocusObject().treeInterceptor is not self.buffer or not self.buffer.isReady:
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
                candidate = self.object_for_field(attrs)
                if candidate is not None:
                    if attrs.get(ID) == "hue_bar":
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


@lru_cache(maxsize=2)
def router_text_info_class(base):
    class RouterTextInfoForBrowser(RouterTextInfo, base):
        pass

    return RouterTextInfoForBrowser


def update_focused_document(obj, configured_address):
    buffer = obj.treeInterceptor
    if not isinstance(buffer, Gecko_ia2):
        return
    if not getattr(buffer, "asus_router_navigation", None):
        if not is_router_document(buffer.documentConstantIdentifier, configured_address):
            return
        buffer.asus_router_navigation = RouterNavigation(buffer)
        log.info("ASUS Router Access enabled in %s", obj.appModule.appName)
    if obj.role not in FIELD_ROLES or (obj.name or "").strip():
        return
    try:
        label = field_label(obj, buffer.asus_router_navigation.path)
    except (COMError, AttributeError, LookupError, NotImplementedError):
        return
    if label:
        obj.name = label

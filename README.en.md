# ASUSWRT Accessibility

[Polski](README.md)

An NVDA add-on for navigating the [ASUSWRT](https://www.asus.com/content/asuswrt/) router interface with a keyboard and screen reader. Supports Firefox, Chrome, and Edge.

## Router compatibility

The add-on was developed and tested on the **ASUS ROG Strix GS-BE7200**. Browser tests with NVDA covered Firefox and Chrome.

The add-on should also work on other ASUSWRT routers whose web interfaces use a similar menu and form structure. Feature coverage depends on the model and firmware version. Compatibility with additional models needs testing on those devices. If your router uses a different address, enter it in the add-on settings.

## Installation

1. Download the `.nvda-addon` package from [GitHub Releases](https://github.com/Pates2004/asuswrt-accessibility/releases/latest).
2. Open it, confirm the installation, and restart NVDA. The add-on requires NVDA 2025.1 or later. The same package contains English and Polish. The menus and guide follow NVDA's language.
3. Open the router interface over HTTP or HTTPS. Refresh the tab if it is already open. The add-on automatically recognizes `192.168.50.1`, `asusrouter.com`, and `www.asusrouter.com`.

## Settings and keyboard shortcut

- Open the NVDA menu and go to **Preferences → Settings → ASUSWRT Accessibility**.
- Enter one address per line under **Router addresses**, omitting `http://` and `https://`. The defaults are `192.168.50.1` and `asusrouter.com`. You can specify a port, for example `router.home:8443`.
- Under **Included protocols**, choose **HTTP and HTTPS** (the default), **HTTP only**, or **HTTPS only**.
- **Automatically enable accessibility in supported browsers** is checked by default and covers all browsers with compatible NVDA browse mode. Clear it to select Chrome, Firefox, or Edge under **Browsers in manual mode**. The add-on remembers your choices. **Open ASUS router interface** uses the first address. It opens the Windows default browser in automatic mode or the first selected, installed browser in manual mode.
- **Menu link names** offers add-on names, ASUSWRT names, or both when different. NVDA reads the router's caption when the add-on has no name for an item.
- **Show router menu groups as headings** includes General and Advanced Settings when you navigate by heading with `H` or open the headings list. By default, the captions are read as plain text. Page headings, including the dashboard, remain available in either mode.
- **Prevent unexpected reading cursor movement** keeps your place on ASUSWRT pages when updates shift unchanged content. It also ignores repeated focus on the previous button or link while you are reading and have made no new input. The option is on by default. Tab, dialogs, and form focus work as usual.
- To assign a shortcut, open **Preferences → Input Gestures → ASUSWRT Accessibility**, select **Opens ASUSWRT Accessibility settings**, and choose **Add**. The command starts without a shortcut.

## Navigating the router

| Key in browse mode | Action |
| --- | --- |
| `H` | Next heading |
| `K` | Next link, including menu items and tabs |
| `B` | Next button or switch |
| `E` | Next edit field |
| `D` | Next landmark |
| `NVDA+F7` | Elements List |

`Tab` and `Shift+Tab` include ASUSWRT menu items and tabs. NVDA moves to those items in browse mode when they cannot receive browser focus. On the login screen, `Tab` moves from the last field to **Log in**, and `Enter` submits the form. NVDA reports the technical frames at the top of the login page according to its usual settings.

In Quick Internet Setup, use `Tab` and `Shift+Tab` to move through form fields and buttons such as Previous and Next. Press `Enter` to activate a button. The wizard includes labels for administrator and Wi-Fi fields, including separate bands, and can announce validation messages. Aura RGB controls are on the router dashboard. The system LEDs use a separate switch in **AiMesh → System Settings**.

In Network Map, AiMesh, Open NAT, and AdGuard DNS, press `H` to reach the page content. On the dashboard, activate **Open client list** with `Enter`. NVDA moves to the list heading when it appears. Press `Tab` to reach the close button.

When you enable focus mode manually with `NVDA+Space`, Tab, Shift+Tab, and the arrow keys stay in place on the router page. Press the same shortcut to resume navigation.

On the dashboard, Bandwidth Monitor, Traffic Analyzer, and real-time traffic monitor, use `B` to find the measurements button. Press `Enter` to open a list of the currently available measurements. The dashboard list includes timestamped upload and download samples whenever the chart provides a data table. The real-time monitor list includes the chart scale marks. Use the arrow keys to read each row and `Esc` to close the list.

On the VPN server page, press `B`, `Tab`, or `Shift+Tab` in browse mode to move through the protocol controls. When a switch is visible and its state can be identified, NVDA also reports whether the server is enabled.

In AiMesh Topology, use `Tab` and `Shift+Tab` to move between Clients, Network Information, and Management. NVDA reports the selected tab.

## How it works

The add-on uses IAccessible2 and enriches NVDA's browse mode buffer with roles, names, and states for supported ASUSWRT controls. Router controls invoke the original ASUS action. The router validates and saves the settings. CAPTCHA images, chart data, and some conditional views depend on the firmware and browser.

For graphical VPN server switches, the add-on reads the colors of the small screen area occupied by the visible switch. This analysis runs locally in memory.

See the [user guide](addon/doc/en/readme.html) for details. It is also available in the add-on's settings category.

## Building and reporting issues

Download the source, run `python -m pip install -r requirements-build.txt`, and then run `python build.py`. The build compiles the translation catalog and saves the package in `Installfiles`.

When [reporting an issue](https://github.com/Pates2004/asuswrt-accessibility/issues/new), include the router model, firmware version, browser, NVDA version, screen, and steps to reproduce. For forms, include field labels and the error message. Keep credentials private.

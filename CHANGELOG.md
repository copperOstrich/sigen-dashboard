# Changelog

Release notes for each tagged version. The Docker image is tagged with the same version.

## 2.8.3

Fixes from a second independent audit.

- **A file that can't be read no longer stops the dashboard.** An unreadable upload could make the
  collector exit on start, and every settings save would restart it into the same failure. Any
  error now skips that file, and one that stopped the collector part-way is set aside next time
- **Setting values can't start a new line.** Besides line breaks, characters such as the Unicode
  line separator are now refused, and `sigen.env` is only split on real line breaks, so a value can
  never smuggle in another setting. Values are also limited to 2,000 characters
- **The car's details are hidden on every endpoint** through a public address, including the
  sessions list, not just the main car data
- **"Away" also checks the visitor's own address**, not only the name they used, so a script
  through a port forward can't pass itself off as local. `TRUSTED_HOSTS` now takes ranges too
- **Spreadsheets** with cells far to the right, too many rows or very large sheets are refused
  before they can use much memory
- **A meter reset part-way through a day** (an inverter swap) no longer books the old lifetime
  total onto that day: the day adds up its forward steps instead
- A negative upload size is refused, idle connections are closed after a minute, and live updates
  are limited to 40 connections at once (more fall back to refreshing every 5 seconds)
- The dashboard now listens on IPv6 as well as IPv4, where the machine has IPv6

## 2.8.2

Fixes from an independent audit of the code.

- **Other websites can no longer read the dashboard's data.** The API used to allow any website
  to read it from your browser while you were home, stored keys included. It now allows none
  (list any you want in the new `CORS_ORIGINS`), and revealing a stored key only works from the
  Settings page itself
- **Opened by a public name or address, the dashboard is view only.** A port forward, or a page
  reaching the dashboard through a look-alike name, gets the same treatment as a reverse proxy:
  nothing can be changed and nothing identifying is sent. Names like `nas`, `*.local` and private
  addresses work as before; add others (a Tailscale name, say) to the new `TRUSTED_HOSTS`
- **Long gaps no longer land on one day.** After weeks with the collector off and nothing filled
  in, the meter's whole jump was booked to the day it came back. That day now counts from its own
  first reading
- **Bills for days with no readings** used to pile the whole bill onto the days that did have
  readings. Now only those days' share is used, and Settings and Money say so
- **Grid demand and interconnector flows** come from AEMO's intervention run when it publishes
  one, as that's what actually happened; prices still come from the pricing run
- **Spreadsheet uploads** that would unpack to something enormous are refused before being read
- IPv6 devices on your home network can change settings
- The reMarkable installer only uses plain host names for the dashboard's address
- The printable report's tables scroll sideways on a phone, and the tabs wrap on narrow screens

## 2.8.1

- **The payback graph counts down to zero.** It now shows what's left to pay off, starting at the
  system's cost and falling like a loan balance; each view's projection ends where it reaches $0,
  the day it pays for itself. The separate cost line is gone, since zero is now the finish line
- The graph's dollar scale is on the right, beside today and the projection
- The tooltip shows one line per view ("$21,084 left"), whichever part you point at: estimated,
  recorded or projected, instead of every part of every view
- **Years on long time axes.** Charts spanning years label each year ("2028"), and ones spanning
  months line their labels up so January carries its year ("Jan 2027"), instead of repeating
  "May, Nov" with no year. This also tidies the Lifetime chart

## 2.8.0

- **Payback graph.** Money now shows the savings adding up over time since the system was switched
  on, against what it cost:
  - dotted while estimated (the days before the collector started, at the average daily saving),
    solid for the days recorded
  - the system cost as a line across, and each view carried on dashed at its recent daily saving
    to where it crosses that line, with the date in the legend
  - click a view in the legend to show or hide it (remembered in the browser); Amber and Amber +
    fuel are shown to start with, the Default Market Offer views hidden
  - `/api/money` gives each view's running total (`running`)
- **Removed** Money > Trading. The `/api/trading` endpoint stays

## 2.7.2

- **Link to the forecast itself.** In Weather and solar, "from Open-Meteo" now opens Open-Meteo's
  forecast page for your location in a new tab, set to the next 7 days of temperature, chance of
  rain, cloud and sunshine, with its chart under Preview. Through a public web address there's no
  link, since it would carry your location

## 2.7.1

- **Car charging on phones uses the full width.** The calendar's squares now fill the panel
  exactly: the whole year on a wide screen, and on a phone the latest weeks that fit at a size
  that's easy to tap (about the last four or five months), with no sideways scrolling and the
  Mon/Wed/Fri labels always visible. The recent sessions table spans the full width on a phone too
- **Tap a day** on the calendar (phones have no hover): its kWh, solar share and cost show in the
  line beneath it, and stay there across refreshes

## 2.7.0

- **Car charging, redesigned.** The 48-hour timeline is replaced by:
  - four figures: this month, this year, the share of the last year's charging from your own solar
    and battery, and the cost per 100 km (grid energy at what you paid plus solar at what it would
    have earned exported, at the car's kWh per 100 km)
  - **a year of charging, a square a day**, like GitHub's contribution graph, coloured by kWh in
    five steps that fit how your car charges. Hover a day for its kWh, cost and solar share; days
    before readings began are faded; on a phone it opens on the latest weeks
  - a simpler **Recent sessions** list (day, time, kWh, solar share, cost, saved against fuel),
    with the fuel savings as one line beneath it
  - the charger's state as one line under the heading
- **Removed** from the car panel: Plan a charge. The `/api/ev-plan` endpoint stays
- **Removed** from Money: the Plans tab (What if). Money now opens on Payback, with Trading beside
  it. The comparison plan setting still feeds Payback, and `/api/whatif` stays
- `/api/ev` includes the year calendar (`calendar`), kept for 10 minutes

## 2.6.0

- **Grid voltage and frequency over time.** System > Health > Over time has a new **Grid** view
  with two charts, one above the other:
  - **Voltage:** each day's highest, average and lowest, against the 253 V upper limit (230 V
    +10%), above which the inverter turns its exports down
  - **Frequency:** each day's highest and lowest, against the grid's normal 49.85 to 50.15 Hz band
- The collector now records each day's grid frequency (voltage was already recorded), skipping
  readings that can't be real, such as when off grid. Frequency history starts from this version
- The trend charts can now show two charts in one view, each with its own heading and legend

## 2.5.3

- **Nothing that identifies you through a public web address.** Through a reverse proxy, the
  dashboard keeps its energy figures but leaves out:
  - the site's coordinates and place name (weather)
  - the inverter's serial number and its address on your network (live data and live stream)
  - the car models and nearby fuel stations, which give away the suburb (car charging)
  - the retailer site and meter reference (prices)
  - every setting's value, not just the sensitive ones
  - the raw register readings (`/api/debug`), which are refused outright
- **HEAD requests** (`curl -I`, uptime checkers) now get a proper answer instead of 501
- The smoke test checks all of the above, and that the pages show no blanks or errors

## 2.5.2

- **Safe behind a public web address.** A request that arrives through a reverse proxy (it carries
  an `X-Forwarded-For`, `X-Forwarded-Host`, `X-Forwarded-Proto`, `Forwarded`, `X-Real-IP` or `Via`
  header) can view the dashboard but can't change settings, read stored keys, or upload, back up,
  run maintenance or send test alerts, whatever address it seems to come from. Before, a proxy or
  tunnel in the dashboard's own network (which shows up as `127.0.0.1`) counted as the home
  network. The settings page says why it's read-only
- README: a new section, "Reaching it away from home": a VPN, or a password-protected public
  address through a reverse proxy, never port forwarding
- The smoke test checks that settings, keys and changes are refused through a proxy

## 2.5.1

- **The MCP server has moved to its own branch.** `mcp-server/`, its image build, its tests and the
  dashboard-plus-MCP compose file are now on the
  [`mcp-server`](https://github.com/copperOstrich/sigen-dashboard/tree/mcp-server) branch, unchanged
  and complete, so main is just the dashboard while the home-network AI setup is planned. No new
  MCP images are built from main; the dashboard itself is unchanged
- The test workflow is standard library only again

## 2.5.0

- **History > Lifetime.** A new tab with everything the system has done since it was switched on:
  - totals for solar made, home use, the car, bought, sold and battery delivered, from the
    inverter's own lifetime counters (so the time before the dashboard was installed counts too)
  - a year-by-year table from the readings here, with a "Before records" row for the rest
  - lifetime solar over time, and when it passes the next milestone at the recent rate
  - self-sufficiency, share of solar used at home, battery round trip, best day and month, and
    the net cost since recording began
  - CO2 avoided, at your state's official grid emission factor (National Greenhouse Accounts
    2025-26: NSW 0.64, VIC 0.78, QLD 0.67; SA 0.23 from 2024-25), or your own from the new
    setting Settings > Money > Grid emissions (`GRID_CO2_KG_KWH`)
  - new API `/api/lifetime`, kept for 10 minutes
- **MCP server:** a new tool, `lifetime_totals`, and `lifetime` added to the endpoints
  `dashboard_api` can read (now on the `mcp-server` branch)

## 2.4.0

**Home Energy MCP server.** A separate, optional container
(`ghcr.io/copperostrich/sigen-dashboard-mcp`) that lets Claude, or any app that speaks the Model
Context Protocol, answer questions from your own dashboard. Setup is in
`mcp-server/README.md` (now on the `mcp-server` branch, since 2.5.1). The dashboard itself has no
changes in this release apart from its version number.

- **14 read-only tools** over the dashboard's HTTP API:
  - `home_energy_now`, `electricity_prices`, `battery_outlook` and `best_time_to_use_power`
  - `plan_ev_charging` and `ev_charging`
  - `energy_by_day`, `energy_by_month` and `power_history`
  - `weather_and_solar_forecast`, `battery_health`, `system_health` and `money_summary`
  - `dashboard_api`, which reads any other listed endpoint. Settings, backups, debug dumps, the
    live stream and anything that changes state can't be reached
- **It never talks to the inverter**, so it adds no Modbus load. Every tool is marked read-only,
  and none can change settings, the battery or the charger
- **Security:**
  - every request needs `Authorization: Bearer <MCP_TOKEN>`, checked in constant time, and the
    server won't start with a token under 16 characters
  - `MCP_ALLOWED_HOSTS` optionally refuses requests addressed to any other host name (a guard
    against DNS rebinding)
  - `/health` is open, for container health checks, and gives only the version
  - meant for your home network or VPN only. Don't port-forward it
- **Connecting:**
  - Claude Desktop connects through the `mcp-remote` bridge
  - Claude Code connects with `claude mcp add --transport http`
  - on a PC, `python energy_mcp.py stdio` runs without a token
- **Deployment:**
  - `qnap/docker-compose.own-ip-with-mcp.yml` runs the dashboard (on its own IP) and the MCP
    server together on one qnet network
  - the MCP README has the service to add for the ordinary port-8088 setup
- **Builds:** a new workflow, `Build MCP server image`, builds amd64 and arm64 images when
  `mcp-server/` changes on main, and for release tags. `latest` follows main
- **One version number:** the MCP server, the dashboard and both images all carry the same version
  (2.4.0 here), and a test fails if they drift apart or the changelog's newest entry doesn't match
- **Tests:** `tests/test_mcp.py` runs in CI:
  - each tool against a fake dashboard
  - the token gate and the short-token refusal
  - a real MCP session over HTTP
  - every tool against the collector running on its simulator, so a dashboard API change that
    would break the MCP server fails the build
- Uses the MCP Python SDK 2.3 (`mcp==2.3.*`) on Python 3.12, and runs as a non-root user

## 2.3.0

- **Solar held back by a VPP.** Solar > Limits has a new reason, **VPP**, for solar turned down
  for reasons other than a negative feed-in price, with the kWh, what those exports would have
  earned, and a monthly total:
  - **confirmed** minutes, when the inverter reports a solar or export limit that a VPP or remote
    controller set and the solar sat at it. The collector now reads those control limits (holding
    registers 40029 to 40045, every 30 seconds, read only) and stores them each minute; if they
    can't be read it backs off for an hour and everything else carries on
  - **inferred** minutes, in VPP scheduling or remote EMS mode, when the solar was just covering
    the house with the battery idle and room in it, which cloud doesn't do
  - in VPP mode the negative-price reason is labelled as the VPP's as well
  - the tab says what the inverter reports right now (remote control on or off, any solar,
    export or charging limit), and `/api/debug` includes the raw control values
- The simulator has occasional VPP curtailments with a solar limit, for testing

## 2.2.2

- **AEMO market data works again.** AEMO retired the feeds behind its old NEM data dashboard on
  9 November 2026 (they now return errors), so the Grid panel went blank. The collector now reads
  AEMO's official public files on NEMWeb instead, with no account or key:
  - prices, price status, demand, interchange and interconnector flows for every region every
    5 minutes, and AEMO's 30-minute forecast whenever a new one is published
  - the generation mix from each large generator's output and AEMO's registration list (which
    fuel each one uses), refreshed weekly and kept in the data folder
  - after a restart the price history is caught up for up to 3 hours
  - each part still fails on its own, so a problem with one file never blanks the rest
- **EnergyConnect**, the new NSW to South Australia interconnector, shows in the tiles and map
  views, and as a note under the chain view
- Interconnector bars cope with limits that cross zero (when AEMO forces a link one way)

## 2.2.1

- **Battery > Health**: the Cycles tile shows how far through the battery's rated cycle life it is
  and when that would be reached at the rate so far, for example "1.8% of 10,000 rated, reached
  about Aug 2063". The rating is a new setting, **Rated cycles** (Settings > Battery,
  `BATTERY_RATED_CYCLES`), 10,000 by default: the SigenStor BAT datasheet's figure (full cycles at
  25°C). The projection uses the average since the system was switched on once there are three
  months of readings, otherwise the last 30 days
- Battery > Health's tiles fit the width they have, rather than assuming six across

## 2.2.0

- **Downtime filled in from the inverter's counters.** When readings resume after the collector
  was off for more than 5 minutes (a container restart, the NAS off, the network down), the gap is
  filled from the SigenStor's lifetime counters, which kept counting:
  - the energy each way is exact, and so is the share after midnight (from today's counters), so
    daily and monthly totals, Money and payback are right
  - the minute-by-minute shape is estimated (solar from the weather model, home use from your
    usual use), with the battery's charge following the energy in and out and staying above its
    reserve; charts shade those stretches as "estimated"
  - solar limits, solar vs weather, battery trading, always-on use and the usual-use profile leave
    estimated minutes out
  - System > Recent events says what was filled in ("The collector was off 3:10 am to 3:52 am ...")
  - not filled: gaps over 31 days, or a counter that went backwards (an inverter reset or swap)
- The simulator now carries its counters on from the database across restarts, as an inverter does
- Tests: exact totals, the midnight split, counters only going up, gaps that aren't filled

## 2.1.2

- **iPhone fix**: scrolled to the very bottom, the page no longer jumps up a panel or two. A panel
  that hid for a moment when its data blipped made the page shorter for an instant, and Safari
  pulled the view up by that much (it doesn't keep your place the way Chrome does). Now:
  - Car charging stays visible through a reading without the charger's state, hiding only once
    it's been gone for 10 minutes
  - when the page gets shorter for a moment while you're near the bottom, it keeps its height and
    your place until the content is back, you scroll away, or a few minutes pass; it never holds
    you once you scroll yourself

## 2.1.1

- **Ultrawide fix**: the panels no longer keep rearranging (two layouts swapping about twice a
  second). At one column width Battery switched to its side-by-side layout, which changed its
  height, which changed how the columns packed, which changed the width back. Now:
  - on an ultrawide's columns, Battery and System stay as tabs
  - only a panel appearing, being switched off or moved repacks the columns, not changes inside a
    panel
  - a scale that overflowed once it was drawn isn't tried again until something real changes
    (a resize, a panel appearing); one second look after each change can still go up a step,
    so it settles on the largest scale that fits

## 2.1.0

- **A good time to use power?** An indicator at the top of the dashboard, from Free through Good,
  Normal and Dear to Spike, with an icon and a colour for each. It goes by what an extra kWh costs
  you right now: spare solar at the feed-in it would have earned, battery energy at what the house
  will pay later, grid power at its price. Click it for why, how long it stays good or when the
  next good time is, any spike coming, the scale, and the best times to run appliances
- Settings > Dashboard: **Good time scale** adaptive (your own prices over the last fortnight,
  the default) or fixed (**Fixed prices**, `15,35` c/kWh); **Green means** cheap, or cheap and
  renewable (with the **Renewable share for green**, 50%)
- **Best times** moves from Forecast into the indicator's drop-down, so Forecast is one view
- The price-spike banner is gone: the indicator shows a spike (and pulses)
- **Forecast**: battery charge, solar and home use on one chart, kW on the left and charge on the
  right
- Tests: the levels, the adaptive scale, the next good stretch, the fixed-prices setting

## 2.0.2

- Fixes Money's tabs in 2.0.1's last commit (Plans had ended up inside Trading). Payback · Plans
  · Trading, opening on Payback
- Test: every tab sits directly in its panel, in the expected order

## 2.0.1

- **Battery** has three tabs, Now · Health · Over time, and keeps the same height whichever is
  showing (the tallest tab sets it), so the row beside Right now doesn't jump. At full width all
  three show together: Now on the left, Health above Over time on the right
- **Money** opens on Payback, now its first tab: Payback · Plans · Trading
- **System**'s chart opens on the inverter's temperature (Insulation is the other choice)

## 2.0.0

A cleaner dashboard: ten panels instead of twenty-one, related things together in tabs, and
nothing shown twice. Your Arrange panels layout carries over (a merged panel takes the place of
the first one it replaced), and each panel remembers the tab you last chose.

- **Forecast**: Next two days · Best times. Battery outlook and Weather and solar forecast are
  one: the outlook chart now has the solar so far as well as expected, and the weather is a line
  for now plus four day cards, so tomorrow's solar is shown once (not three times) and there's one
  solar chart, not two
- **History**: Power · Days · Months · Always-on. Replaces Power and battery charge, Daily
  energy, Monthly summary and Always-on use
- **Money**: Plans · Payback · Trading. Plans (What if) is the only plan comparison now, so
  there's one figure per plan instead of two that disagreed; Money's month-by-month plan table,
  "Is your retailer worth it?" and its battery trades list are gone (Trading covers trades, and
  bills against the data are in Settings > Bills)
- **System** is full width by default, Status beside Health
- No more repeats:
  - Battery's Now no longer shows health (it's on Health) or the power (it's on Right now)
  - Battery temperature over time is under Battery > Health; System > Health has the inverter's
  - The car panel no longer repeats this session's energy or the charger's Modbus unit (System has it)
  - Data feeds no longer repeats Backups and Home Assistant, which have their own lines
  - Your price no longer repeats the renewables share (The grid has it)
  - Right now's caption, which repeated the diagram, is kept for screen readers only
  - Battery > Health no longer repeats the battery's size
- What if's explanation folds away under "How this is worked out"
- Payback's setup hint points to Settings rather than naming setting keys
- README screenshots retaken for the new layout; `tools/screenshots.js` makes them from the
  simulator
- Ultrawide: with less to show, everything fits at a larger scale (85% rather than 75% on a
  5120 × 1440 screen)

## 1.24.1

- **Battery** and **System** show their tabs side by side, with no tab bar, when the panel is
  wide enough (about 1,100 px, such as Full width in Arrange panels): Now beside Health, Status
  beside Health. Narrower, they go back to tabs. Battery's Now drops its health line then, as the
  Health tile beside it shows the same

## 1.24.0

Consolidation, step 1 of 2: fewer panels, related things together in tabs. Each panel remembers
the tab you last chose in that browser, and a tab with nothing to show yet is left out.

- **Battery**: Now · Health. Health brings together Battery wear and the battery's health over time
- **Solar**: Strings · Limits · Long term (Solar vs weather). Replaces Solar strings and Solar limits
- **System**: Status · Health (insulation and temperatures over time)
- **Prices and the grid**: Your price · The grid. Replaces Electricity price and The grid. With
  retailer prices, the wholesale line and figure are no longer repeated in Your price (they're on
  The grid)
- **Trends** is gone: each chart is in its subject's panel. The string-share chart is dropped, as
  Solar vs weather's "vs the others" lines show the same thing
- Your Arrange panels layout carries over: a merged panel takes the place of the one it replaced
- Panels in a third of the width (Battery, System) lay their tiles out in two columns

## 1.23.0

- **What if** panel: your own recorded hours played back through a battery model and priced for a
  year on each plan, with the battery run the way that plan rewards (soaking up solar; on time
  of use also charging in the cheap hours for the peak; on wholesale prices also charging when
  power is about free and selling into $1/kWh spikes). Columns for your system as it is, without
  the battery, with more battery and with more panels (amounts adjustable). Respects the export
  limit and the inverter's ceiling. The wholesale row is anchored on what the recorded hours
  actually cost, with a check line showing how far the idealised model differs
- NSW presets (Ausgrid, Endeavour) now include the 2026-27 Default Market Offer **time of use**
  plan alongside the flat rate, so the Money panel compares both
- Tests: the battery model moving solar to the evening and charging for a time-of-use peak

## 1.22.0

- **Solar vs weather** (a new tab in Trends): each day's solar in clear, unrestricted hours
  against what the weather model says the roof could have made, smoothed over 15 days. The whole
  array line shows slow losses (dirt, panel ageing); each string's line shows it against the
  others. Strings are flagged against the same weeks a year earlier (shares move with the
  seasons), the whole array when it falls 8% under its first month. The weather model's hourly
  figures are now kept, and the last 92 days are fetched once so the chart starts with history
- **Targets** (Settings > Targets): a self-sufficiency percentage and a monthly net cost to aim
  for, the same all year or by groups of months (`12-2:90,3-11:70`). The Monthly summary shows
  this month so far, where it's heading and whether it's on track; past months show made or
  missed, with a tally
- Tests: target parsing and the month-end projection

## 1.21.0

- **Ultrawide monitors**: when the window is about 3440 × 1440 or wider (more than twice as wide
  as it is tall), every panel shows at once, in columns, with no scrolling. Panels keep the
  Arrange panels order, and are scaled down only as far as needed for everything to fit (to 75%
  at most). It repacks itself when panels appear or change size, and goes back to the normal
  layout when the window is narrower (half of a 5120-wide screen keeps the normal layout).
  **Arrange panels → On very wide screens** turns it off

## 1.20.0

Problems that reach you: **phone alerts** through ntfy (free, no account; iPhone and Android app
notifications, not SMS).

- Settings > **Phone alerts**: **Generate** a private random topic, save, subscribe to it in the
  ntfy app, and **Send a test**
- Alerts for new alarms, a solar string down or low, insulation faults, the inverter not
  answering for 10 minutes, a backup failing or the disk filling up, a data feed failing for an
  hour, and a storm forecast while the battery is expected to be under half full. Choose which
  with **Alert me about**
- Each problem is sent once when it starts and quietly when it clears; what was sent is kept, so
  saving a setting (which restarts the collector) doesn't send everything again
- **Quiet hours**: warnings arrive without a sound; faults still make one
- **Weekly summary** on the day and time you pick: solar, use, self-sufficiency, cost, best day,
  price spikes, and anything still needing a look
- Messages carry the system's status only: no address, location or links to the dashboard
- Data feeds shows whether the last alert got through
- Own ntfy server: `NTFY_SERVER` and `NTFY_TOKEN`
- Tests: when alerts are sent, held back, cleared and kept over a restart; quiet hours; the
  weekly summary; the smoke test sends a test alert to a stand-in ntfy server

## 1.19.0

Less upkeep: the monthly chores, from the Settings page (home network only; no restart needed).

- **Bills**: add a bill (period, energy charges, export credit, average rate), edit or remove it.
  Each bill sits beside what the data had for its period. Overlapping bills are refused, and
  removing one also removes day costs that were only estimated from it
- **Import files**: choose or drop an Amber usage report, mySigen Energy export or bills CSV and
  it's imported straight away, with what happened shown underneath and a list of earlier files.
  Only .csv and .xlsx, up to 40 MB
- **Database**: size, unused space, history span and free disk space, with a warning when the disk
  is getting full and a button to compact the database
- **New version notice**: the collector checks GitHub's public releases twice a day; when a newer
  one is out the Settings gear gets a dot, the footer says so, and Settings > Version gives the
  image tag to switch to. Turn it off with **Tell me about new versions** (`UPDATE_CHECK=off`)
- Money figures refresh as soon as a bill or import changes past days
- Tests: bill checks, upload names, version comparison; the smoke test adds, edits and removes a
  bill, uploads files, compacts the database and sees a (simulated) new version

## 1.18.0

- **Battery outlook learns the weather**: daily home use over the last fortnight is compared with
  each day's mean temperature (degrees of heating below 18°C and cooling above 24°C). Where they
  clearly go together, each forecast day's use is scaled for its forecast temperature, and the
  advice says so ("tomorrow's home use is set about 15% higher for the weather")
- **Expected cost** for the rest of today and for tomorrow in the Battery outlook, from the
  projected grid energy in and out at your retailer's forecast prices (where the forecast reaches)
- **Car charging plan** (Car charging panel): enter the kWh the car needs and when you leave, and
  it picks the cheapest times before then from spare solar and the price forecast (one unbroken
  block when that's within 5% of the cheapest split), with the cost against starting straight
  away. Uses the charger's rated power when known, otherwise 7 kW
- Battery outlook times are now written without a C-library-specific format and follow the Time
  format setting
- Tests: the temperature link and the charging plan

## 1.17.0

- **Battery trading** panel (from the collector's minute readings, last 30 days):
  - how much the battery sold to the grid, at what average price, against each day's best hour
  - every price spike (feed-in at $1/kWh or more): when, the peak, what was sold and earned, the
    battery's charge going in, and whether it was **caught** (at least half of what the battery
    could have sold from its charge above the reserve, at the fastest export seen) or **missed**,
    and why (battery low, or charge left but not sold); and what full exports could have added
  - **a higher backup reserve** (10, 20 and 30 points up): the extra grid energy it would have
    cost, what the held-back energy could have earned in spikes missed for lack of charge, and
    the extra hours of outage cover at your always-on use
- Tests: trading

## 1.16.1

- **Time format** setting (Settings, Dashboard): 12-hour (6:30 pm, the default) or 24-hour (18:30)
  for every time on the dashboard, charts, report, year in review and widget, whatever the
  browser's language would choose. In 24-hour mode a time on the hour shows as "18:00" rather
  than a bare "18" (as the storm warning did)

## 1.16.0

- **Your bills against the data** (Money panel): each bill beside what the dashboard had for its
  period before the bill took over (Amber's figures, a usage report, or its own pricing) and the
  difference, so you can see how close Amber's daily figures run to the final bill
- **Printable report**: a new "Also this month" section with solar held back (and the main
  reason), price spikes and what they earned, the month's always-on use and battery cycles
- **Year in review** (Monthly summary, Year in review): the last 12 months (or since the start)
  with solar made, use, self-sufficiency, money bought, sold and saved against the Default
  Market Offer, payback, battery cycles, solar held back and price spikes; monthly charts of
  solar and net cost; and highlights such as the best solar day, the biggest earning day and the
  longest run barely using the grid. Prints to A4
- Internal: `sigen_collector.py` is now just the entry point. Settings live in `config.py`, the
  collector loop in `loop.py` and the HTTP API in `api.py` (with the database in `store.py`)

## 1.15.1

- Internal: the database code (minute readings, prices, retailer costs, bills, car sessions,
  events and the queries behind the dashboard) moved out of `sigen_collector.py` into its own
  module, `collector/store.py`. No change to how anything works; unit and smoke tests pass

## 1.15.0

- Payback, retailer views: days from before the collector ran (mySigen imports) are now priced
  hour by hour when an Amber usage report covers them: the day's home use is spread over the
  hours the way the house usually uses it (learned from the collector's own recent days) and
  priced at each hour's actual Amber price, instead of the day's average price. Evening-heavy
  use is no longer undervalued, so those days' savings come out higher (and closer to the truth)
- Amber usage reports' 5-minute prices are kept for this (re-import a report to add them)
- System panel: **Data feeds** lists the inverter, retailer prices, AEMO, weather, fuel prices,
  Home Assistant, backups and disk space, each with its status, when it last updated and any
  error (hover)
- Tests: hourly pricing of imported days

## 1.14.0

- **Bills win**: a bill now sets its period's costs exactly. Each day's bought and earned amounts
  are scaled so the period adds up to the bill, so billed months match to the cent and stop
  moving. Bills imported before this are picked up again from the `import` folder automatically
- **Amber usage reports**: the 5-minute usage CSV from the Amber app or monthly email can go in
  the `import` folder; each day's costs come from it exactly (by Amber's own Day column) and
  aren't replaced by Amber's API figures. It also reaches back further than the API's 90 days
- **Supply charge by date**: `RETAILER_SUPPLY_C_DAY` takes `2026-05-10:108.96,2026-07-01:119.6` so
  months before a price change use the rate in force then (a single number still works)
- Money panel: months are tagged **provisional** (some days still on Amber's estimates or the
  dashboard's own pricing), **billed** (matches your bill) or **spike** (a price spike earned or
  cost real money that month), and recent spike days are listed with what they earned and, where
  the collector was running, the peak price and how long it lasted
- **Tests**: unit tests for settings checks, importers, bill scaling, dated rates, export-limit
  learning, appliance timing, MQTT packets and backup pruning, and a smoke test that runs the
  collector on the simulator and checks every page and endpoint, a settings save and restart, and
  the cross-site guard. Both run on every push
- `ROADMAP.md`: the plan for the next phases

## 1.13.0

- **Always-on use** panel: what the house draws overnight without the car (the quietest
  tenth of midnight to 5 am), the last week against four weeks ago, what a year of it adds up
  to and costs, and each night over the last 90 days
- **Storm warnings**: when thunderstorms are forecast in the next 36 hours, a banner says when
  and how full the battery should be by then, with a suggestion to raise the backup reserve in
  the mySigen app if it won't be nearly full. Also logged as an event
- README: screenshots of the new panels (Solar limits, Battery wear, Always-on use, Best times
  to run appliances), the three grid styles and the Settings page; the complete-dashboard and
  prices screenshots are updated

## 1.12.0

- The grid: the all-regions map is restyled to match the rest of the dashboard, in a choice of
  three styles (Settings, Dashboard, Grid panel style):
  - **Region tiles** (default): a tile per region with price, demand, renewable share and
    flow, and a bar per interconnector showing how full it is against its limit (the separate
    interconnector list at the top is dropped, as this covers it)
  - **Nodes and wires**: like Right now, with each region's ring coloured by price against the
    market average and moving wires sized by the power flowing
  - **Chain**: the regions in a line as the grid connects them
- Whole-market figures (average price and your region's rank, demand, renewable share, flow
  into or out of your region) now sit in a tile row

## 1.11.1

- Battery wear: Energy through it shows when the warranty energy limit
  (`BATTERY_WARRANTY_MWH`) is projected to be reached, from the average since the battery was
  switched on (or the last 30 days while there's less than three months of history). It turns
  amber if that comes before the warranty's years run out; hover for the rate used

## 1.11.0

- **Backups**: the database is copied each night (2:30 am) while the collector keeps running,
  checked and gzipped into `backups` in the data folder. The last 7 days and 4 weeks are kept.
  The System panel shows the last one, with Back up now from your home network
- **Solar string health**: each string's usual share of the solar is learned for every hour of
  the day, so regular shade doesn't count. A Vs usual column in Solar strings, an amber notice
  after two days under 85% of usual, and a red alarm under 40% or when a string stops while the
  others produce
- **Solar limits** panel: solar held back in the last 30 days and this month, and why (export
  limit, negative feed-in price, inverter at maximum, battery full), estimated against the
  weather model, with what those exports would have earned
- **Battery wear** panel: cycles, energy through the battery, round trip, temperature and the
  health trend, against your warranty
- **Best times to run appliances** panel: when to start the dishwasher, washing machine and
  dryer (or your own list) in the next 24 hours, from the battery outlook and price forecast,
  and what that saves against starting now
- **Home Assistant (MQTT)**: publishes the live figures to an MQTT broker, with discovery so a
  Home Energy device and its sensors appear in Home Assistant, including lifetime energy totals
  for its Energy dashboard
- New settings for all of these on the Settings page (Battery, Appliances, Backups, Home
  Assistant, and Export limit under Checks)
- Car charging: the time energy last went into the car is saved with the session, so a restart
  (such as after saving settings) no longer affects when a session ends

## 1.10.0

- New **Settings** page (the gear, top right of the dashboard): every setting in `sigen.env`,
  grouped, with what each does, its default and where its value comes from. Values are checked
  before saving (numbers, dates, roof faces, time zone and so on)
- Saving writes `sigen.env` in the data folder, keeping your comments and order (the previous
  file is kept as `sigen.env.bak`), then restarts the collector in place: no need to touch
  Container Station. Editing the file by hand still works as before
- Settings can only be changed from a device on the collector's own network. From anywhere
  else the gear is greyed out, the page is read-only, and API keys, the inverter's address and
  your location are never sent. Keys are masked at home too, with Show to reveal one
- `SETTINGS_EDIT_FROM` sets which addresses may change settings instead (useful behind a
  reverse proxy, where every visitor looks local), or `none` to make the page read-only
- The dashboard port and data folder are shown but can only be changed in `sigen.env` or the
  container, so a typo can't make the dashboard unreachable

## 1.9.4

- Car charging: the sessions table has a c/kWh column, the session's charging cost per kWh
  (grid energy at what you paid plus solar energy at the export price, free when that price is
  negative). Also in the sessions CSV as `charging_c_per_kwh`
- Car charging: energy not from the grid (solar or battery) is now valued at the export price
  at each moment the car drew it, the same way grid energy is priced at each moment's buy
  price. Before, it used the plain average export price over the whole time the car was
  plugged in, including hours it wasn't charging. Sessions recorded before 1.9.4 keep the
  old method; hover over c/kWh to see which was used
- A session still in progress shows its c/kWh greyed as "so far"
- Monthly summary: on wide screens the tiles size to their content, so labels such as "Solar
  and battery value" stay on one line and only wrap when space is tight

## 1.9.3

- Car charging worked out from the inverter: the inverter's own charger energy counter now
  decides whether the car is charging. Brief disagreements between the two load figures (for
  example while the battery exports hard) could look like the car drawing power and keep a
  finished session open for hours
- Such a session now ends when energy stopped going into the car, not when that was noticed,
  so its end time and charging time are right; a session left open by the old behaviour is
  closed at the time its energy takes at its peak power

## 1.9.2 (Not Published)

- Car charging sessions show the fuel price (c/L) each session was compared at, marked * when
  no price was recorded that day (nearest recorded or your fixed price)
- The sessions table is compact on a phone: start, kWh, fuel price and saving; the rest shows
  on wider screens

## 1.9.1 (Not Published)

- Payback in four views, side by side: your retailer's prices, the same + fuel, the Default
  Market Offer, and the DMO + fuel, each with saved so far, daily saving and payback date
  ("+ fuel" counts the car's charging against the fuel a comparable car would have burnt)

## 1.9.0

- **The Windows desktop app is withdrawn.** Without a paid code-signing certificate, Windows
  Smart App Control (like macOS before it) blocks it. Install the dashboard as an app from
  Edge or Chrome instead (its own window, taskbar icon and Start menu entry), or add it to a
  phone's home screen; the compact widget (`/widget.html`) can be installed the same way.
  If you have the old app, uninstall it from Settings → Apps.
- The dashboard and widget now have app icons and an install manifest for this

## 1.8.0

### The car against a fuel car
- Each charging session set against what a comparable petrol or diesel car would have spent on
  fuel for the same distance (`EV_KWH_PER_100KM`, `COMPARE_L_PER_100KM`, `FUEL_TYPE`), at the
  average price at stations within `FUEL_RADIUS_KM` of home that day, leaving out members-only
  stations (`FUEL_EXCLUDE_BRANDS`, default Costco)
- Live prices from NSW FuelCheck (free key) or WA FuelWatch, recorded a few times a day; or a
  fixed price (`FUEL_PRICE_C_L`)
- Charging cost counts solar energy at what it would have earned exported at the time
- Car charging panel: saved on fuel per session, this month and in total; the sessions CSV has
  distance, litres, fuel price and cost, charging cost and saving
- Payback gets a third view, "+ fuel": the car's energy counted against fuel instead of grid power

### Fixes
- Net cost tiles and the printable report no longer show a minus sign next to "credit", which
  could wrap onto its own line
- Payback dates show the years on a line of their own, so the cells don't wrap mid-phrase

## 1.7.5

- Payback shown two ways side by side: against your retailer's prices, and against the
  Default Market Offer (a standard plan, supply charge included, against everything you paid),
  with saved so far, daily saving and payback date for each, and the difference between them

## 1.7.4

- Import retailer bills for days older than the retailer's service returns: a CSV of bill
  periods (energy charges, export credit, average rate) in the `import` folder. Each bill is
  spread over its days in proportion to each day's grid use and exports, so monthly totals match
  the bills.

## 1.7.3

- `RETAILER_SINCE`: the day you joined your current retailer. Days before it count towards
  payback, priced on the comparison plan (an estimate), and stay out of "Is your retailer worth
  it?"; costs aren't fetched for them
- The log says how many earlier days Amber had costs for and from when (Amber's usage history
  only reaches back about 90 days)

## 1.7.2

- Money: days imported from mySigen are only priced from the retailer's own billed costs (some
  were priced from a part-day of readings, which understated them)
- Payback: the "without solar" cost no longer counts car charging twice (the plant's load
  already includes it), and uses each hour's metered energy at that hour's price, so short gaps
  in the readings don't matter
- A day the collector recorded counts as complete when it has readings near its start and end
  (totals come from the meter's running counters), rather than by counting minutes
- Money shows your retailer's cost split into energy (what the retailer's app shows) and supply
  charge and fee (what the bill adds), with the dates, to check against the app; and how many
  imported days are still waiting for the retailer's costs

## 1.7.1

### History from before the collector
- **mySigen import**: drop the app's daily Energy export (`stationData-...-Energy.xlsx`, Day
  view) into the data folder's `import` folder and restart. Daily history, the monthly summary,
  the Money panel and payback then start when the system did. Imported days never replace the
  collector's own readings.
- With Amber, the collector fetches Amber's daily costs and average prices back to the first
  imported day, once

## 1.7.0

### Money
- New **Money** panel
- **Is your retailer worth it?** Your own grid use and exports, hour by hour, priced on the
  Default Market Offer for your network (`COMPARE_PLANS=nsw-ausgrid`, `nsw-endeavour` or
  `nsw-essential`; the standing-offer price cap, 2026-27) against what you actually paid, month
  by month and over the last 12 months. Add your own quotes, time of use and feed-in in
  `plans.json`. Plan prices are dated, so each year's apply from their start date.
  `RETAILER_SUPPLY_C_DAY` and `RETAILER_FEE_MONTHLY` add your own retailer's fixed charges.
- **Solar and battery payback** (`SYSTEM_COST`, `SYSTEM_INSTALLED`): savings so far against
  what the system cost, the daily saving and a projected payback date
- **Battery trades with the grid**: each time the battery exported to the grid or charged from
  it beyond the house's needs (Amber SmartShift, VPP events), with its energy, price and value,
  and totals for this month and last
- `/api/money`

### System
- The solar strings table is gone from the System panel; the Solar strings panel has it all

## 1.6.4

- The grid: the all-regions map is centred in the panel

## 1.6.3

- **The grid: all regions at a glance.** A map of every NEM region (NSW, Queensland,
  Victoria, South Australia, Tasmania) with its wholesale price, demand, renewable share and
  whether it's importing or exporting, arrows for the flows between regions, and
  whole-market demand, renewable share and average price. A table on phones. Uses the same
  AEMO requests as before; `/api/aemo` adds `regions` and `nem`.
- reMarkable sleep screen away from home: after 3 hours without reaching the collector
  (`AWAY_HOURS`), the tablet shows an "Away from home" screen instead of old figures; the
  live figures come back with the next refresh at home (`/eink.png?away=1` draws it)
- The tablet only uses a real image, so a Wi-Fi login page on a hotel or cafe network, or
  another device at the same address, can't replace the sleep screen
- reMarkable uninstaller: fixed a harmless "head: invalid option" message on the tablet
  (BusyBox's `head` needs `-n 1`)

## 1.6.2

- reMarkable sleep screen: the tablet adds the owner name and number itself, on top of the
  image, so the layout now leaves that strip clear instead of drawing them again
  (`/eink.png?rm=1`); run the installer again to switch
- Fixed the heading not showing on the tablet: the installer's text encoding didn't work with
  the tablet's built-in tools

## 1.6.1

- reMarkable sleep screen: keeps the "Paper tablet is sleeping" heading and can show the
  owner's name and phone number at the bottom, like reMarkable's own sleep screen
  (`OWNER_NAME`, `OWNER_PHONE` and `SLEEP_TITLE` when installing, remembered on the tablet;
  or `?title=&owner=&phone=` on `/eink.png`)

## 1.6.0

### Monthly summary
- New **Monthly summary** panel: solar made, home and car use, bought and sold, self-sufficiency,
  net cost and the value of your solar and battery for any month, with the change on the same
  month last year (or the month before), a 12-month chart and table
- **Printable report** for any month (`report.html`): totals, a comparison with the previous
  month and the same month last year, and every day of the month; print it or save it as a PDF
- Monthly figures as CSV (`/api/monthly?format=csv`)

### Trends
- New **Trends** panel over 3 months, a year or everything recorded:
  - **Strings**: each string's share of the solar, averaged over a week, to spot a string
    slowly losing output (growing shade, dirt, a failing panel)
  - **Insulation**: lowest and average reading each day against the warning and alarm levels
  - **Battery health**: state of health as the battery reports it
  - **Temperatures**: hottest battery and inverter temperature each day
- The collector now keeps daily figures for insulation, battery health, temperatures and grid
  voltage; these trends build up from the day you install 1.6.0. String trends use the
  history already recorded.
- Long charts label months instead of days

### E-ink display (reMarkable 2)
- The collector draws an e-ink version of the dashboard at `/eink.png` (1404 x 1872 for the
  reMarkable 2 by default; `?w=&h=` for other screens): the four flows, battery, outlook,
  a chart of the buy, sell and AEMO wholesale prices for the next two hours, today's totals
  and the solar forecast in high-contrast greyscale
- A one-command installer makes it a reMarkable 2's sleep screen, refreshed every 5 minutes
  while the tablet is awake, and an uninstaller puts everything back
- The Docker image now includes Pillow, used only to draw this image

### Desktop app
- The macOS app is withdrawn until it can be signed with an Apple developer certificate;
  unsigned apps won't open on current macOS. Use the dashboard in a browser on a Mac.

## 1.5.0

### Battery outlook
- New **Battery outlook** panel: where the battery's charge is heading until the end of
  tomorrow, drawn on from the last 12 hours, with expected solar and usual home use below
- Plain answers: whether the battery lasts the night (or when it reaches its reserve), how much
  the house will need from the grid until the sun takes over and what that costs at the
  forecast prices, when solar fills it again and how much is left over
- Advice on grid charging: when the next day's solar will refill the battery anyway, it says
  charging overnight isn't needed; when it won't, it points to the cheapest window
- Home use is your typical use for each hour over the last two weeks, weekdays and weekends
  separately (car charging left out); solar comes from the weather forecast when it's set up,
  otherwise from recent days. It notes when VPP or retailer control may do things differently.
- `/api/outlook` returns the projection and the figures behind it

## 1.4.1

- macOS: the app is now ad-hoc signed, so macOS offers **Open Anyway** (System Settings →
  Privacy & Security) instead of saying the app "is damaged and can't be opened"

## 1.4.0

### Weather and solar forecast
- New **Weather and solar forecast** panel: current conditions, sunrise and sunset, and four
  days of forecast from Open-Meteo (free, no account)
- Solar production forecast in kWh for today, tomorrow and the next two days, plus "still to
  come" today, and an hour-by-hour chart of forecast against what the panels actually made
- The forecast uses the sunshine expected on your own roof faces (`SOLAR_PLANES`: tilt,
  direction and size of each) and then learns from your system, comparing the last two weeks
  of forecasts with real production, so it allows for losses, shading and clipping
- Location from `SITE_LAT`/`SITE_LON`, or `SITE_ADDRESS` looked up once and cached

## 1.3.1

- **Insulation resistance check** (PV wiring to earth). Healthy systems usually read about
  0.5 to 0.8 MΩ, and the inverter protects itself below about 0.37 MΩ. Below 0.5 MΩ shows an
  amber "lower than usual" notice; below 0.37 MΩ a red alarm. Both are logged as events, with
  another when it recovers, and need three readings in a row so one odd reading doesn't
  trigger them. Limits: `INSULATION_WARN_MOHM` and `INSULATION_MIN_MOHM`.
- **Arrange panels**: choose which dashboard panels show, their order (drag, or the arrows)
  and their width. Saved in each browser, so a phone and a computer can differ.
- `SIGEN_CHARGER_UNIT=plant` skips the charger search for chargers without a Modbus address
- **Car charging without the charger on Modbus.** Most installs don't give the Sigen AC
  charger a Modbus address, so it can't be read directly. The inverter still reports it, so
  the dashboard now works out charging from the inverter's own figures: live charging power,
  charging sessions with energy, grid share and cost, and the car in the power flow, charts
  and daily totals. Plugged-in-but-not-charging and charger alarms need the charger itself.
- Version shown at the bottom of the dashboard (collector, and the desktop app when used there)
- Battery cell voltages that the inverter doesn't report are no longer shown as 65.535 V
- AC charger search waits longer for each Modbus id (3 s, or `SIGEN_CHARGER_PROBE_TIMEOUT`),
  since the inverter relays requests to a wired charger
- Accepts chargers whose firmware reports only a power or only a current rating
- When no charger is found, the log and `/api/debug` list every id that answered and what it
  returned, and `/api/debug` shows the plant's total energy sent to an AC charger
  (`total_evac_kwh`), which tells you whether the inverter knows about a charger at all

## 1.3.0

### Car charging (Sigen AC charger)
- Finds a Sigen EVAC AC charger on the system automatically (or set `SIGEN_CHARGER_UNIT`)
  and reads it over the same Modbus TCP connection, read-only
- The car in the live power flow, with its own line on the power chart and its own
  category in daily energy and today's totals; home figures now leave the car out
- Car charging panel: the charger's state in plain words, power, the current offered to
  the car, this session's energy, grid energy and cost, a 48-hour plug-in and charging
  timeline, and recent sessions
- Plug-in, charging, unplug and fault events in the event log, including a note when power
  has been offered for 10 minutes and the car hasn't started charging
- Charging sessions and the full state log (IEC 61851 states) as CSV downloads
- The desktop widget shows when the car is plugged in or charging
- Simulator includes a charger and a car so the panel can be tried without one

### Charts
- Solar strings: a **Daylight** view (now the default) that shows sunrise to sunset only.
  Today runs to the expected sunset; 3 and 7 days fold the nights away so each day's curves
  sit side by side. Sunrise and sunset come from when the strings start and stop producing,
  so they follow the seasons. **All hours** brings back the full timeline.
- Power chart: a **Today** range, from midnight to now

## 1.2.0

The first public release.

### Dashboard
- Live power flow between solar, battery, home and grid, with a plain-language summary
- Battery detail: charge, usable energy, time to full or empty, health, cell temperatures
  and voltages, reserve and charge limits
- Today's totals, self-sufficiency and net cost
- Power and battery history from 24 hours to 30 days, with a crosshair tooltip
- Daily energy for the last 30 days, including an **All** view that balances energy in
  (solar, bought, from battery) against energy out (home, sold, to battery), plus a cost view
- Solar strings chart: power, voltage and current for every PV string the inverter reports
  (1 to 36), with each string's energy, share, peak and peak time for the day
- System status, alarms decoded from Sigenergy's Modbus protocol, PV strings and an event log
- Light and dark mode, and a layout that works on a phone

### Prices and the grid
- **Amber Electric**: live buy and sell prices, 24-hour forecast, spike alerts, "cheapest
  2 hours ahead", and daily cost from Amber's metered data
- **LocalVolts**: the same, using LocalVolts' marginal import and export prices and
  metered costs
- **AEMO** (no account needed): 5-minute wholesale price and forecast for your region,
  demand, generation mix and renewable share, interconnector flows, price-cap flags

### Desktop app (Windows and macOS)
- Always-on-top compact widget and full dashboard window, with one-click switching
- Lives in the tray / menu bar; start at login; keep-on-top toggle
- Checks for new releases and offers to download and install them

### Collector
- Reads the SigenStor over Modbus TCP, strictly read-only; Python standard library only
- Built-in simulator so everything can be tried before Modbus TCP is enabled
- Minute-level history in SQLite for about two years; per-string PV logging with CSV export
- Settings from environment variables or a `sigen.env` file in the data folder
- Multi-arch Docker image (amd64, arm64) and a ready-made QNAP Container Station setup
- Stops cleanly when the container is stopped
- `/api/debug` diagnostics; unsupported alarm registers on some firmware are ignored
  instead of showing false faults

# Parcel App Delivery Tracker

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=petergCA&repository=parcelapp&category=integration)

A Home Assistant integration that pulls your active deliveries from [Parcel App](https://parcel.app) and exposes them as a sensor with full delivery detail attributes — plus a bundled Lovelace dashboard card, so one install gives you both the data and the UI.

A Parcel App premium subscription is required for API access (see their website for pricing). This integration is not affiliated with Parcel App — just built by a passionate user who wanted to track their deliveries in Home Assistant.

## Features

- **Bundled Lovelace card** (`custom:parcelapp-card`) — installed and registered automatically, no separate download
- Single `sensor.parcel_deliveries` entity — state is the count of active deliveries
- Full delivery attributes per package: tracking number, carrier, description, expected date, days to delivery, event timeline
- Robust delivered detection that avoids false positives (e.g. "will be delivered one business day later" is not treated as delivered)
- Configurable filter mode: `active` (in-transit only) or `recent` (includes recently delivered)
- Reconfigure in place: enter a new API key or switch the filter mode without removing the integration
- Hide surprises: put 🎁 in a package's name to keep it off shared dashboards
- Manual refresh via the `parcelapp.refresh` service call
- Polls automatically every 10 minutes (the Parcel API allows 20 requests per hour)

## Requirements

- Home Assistant 2024.7 or newer
- A [Parcel](https://parcel.app) premium account and its API key, which you create at [web.parcelapp.net](https://web.parcelapp.net)

<!-- ha-marketplace:exclude-start -->
## Installation

### Home Assistant 2026.11 or newer (Marketplace)

1. Go to **Settings → Marketplace** and select **Add from link**
2. Enter `https://github.com/petergCA/parcelapp` and select **Add**
3. Open **Parcel App Delivery Tracker** and select **Install**
4. Restart Home Assistant

### Home Assistant 2026.10 or older (HACS)

1. In HACS, go to the three-dot menu → **Custom repositories**
2. Add `https://github.com/petergCA/parcelapp` with category **Integration**
3. Click **Install** on the Parcel App Delivery Tracker entry
4. Restart Home Assistant

### Manual

1. Download the [latest release](https://github.com/petergCA/parcelapp/releases/latest) and unzip
2. Copy the `parcelapp/` folder into `/config/custom_components/`
3. Restart Home Assistant

Later releases show up under **Settings → Updates** (or in HACS). Restart Home Assistant after each update.
<!-- ha-marketplace:exclude-end -->

## Setup

1. Go to **Settings → Devices & Services → Add Integration** and search for **Parcel App**
2. Enter your API key and choose which deliveries to show

## Configuration

| Option | Description | Default |
|---|---|---|
| `api_key` | Your Parcel App API key | required |
| `filter_mode` | `active` (in-transit only) or `recent` (includes delivered) | `recent` |

### Changing the API key or filter mode

You don't need to remove the integration to change either setting:

1. Go to **Settings → Devices & Services → Parcel App Delivery Tracker**
2. Open the three-dot menu on the entry and choose **Reconfigure**
3. Enter a new API key, pick a different filter mode, or both, then submit

Leave the API key field blank to keep the key you already have. A new key is checked with Parcel before it is saved, so a mistyped key is rejected and your current setup keeps working. The integration then reloads by itself; your sensors, their history and your dashboards are unchanged.

Checking a new key uses one of the 20 requests per hour that Parcel allows. If Parcel is rate limiting you, the form says so and saves nothing; try again later.

## Sensor Attributes

The `sensor.parcel_deliveries` state is the count of packages. The full data is in the `deliveries` attribute — a list of objects, one per package:

| Attribute | Type | Description |
|---|---|---|
| `tracking_number` | string | Carrier tracking number |
| `carrier_code` | string | Carrier identifier (e.g. `ups`, `usps`, `fedex`, `amzlus`) |
| `description` | string | Package description from Parcel App |
| `status_code` | string/int | Raw status code from the API |
| `date_expected` | string | Expected delivery date/time |
| `days_to_delivery` | int | Days until delivery (negative = past due, 0 = today) |
| `latest_event` | string | Most recent tracking event text |
| `events` | list | Full event timeline — each item has `event` and `description` |
| `delivered` | boolean | Whether the package is considered delivered |

### Hiding gifts

Put 🎁 anywhere in a package's name in the Parcel app. On the next refresh the package is left out of `sensor.parcel_deliveries`, so it disappears from the bundled card and from any template or count that reads that sensor. Remove the 🎁 to bring it back.

`sensor.parcel_deliveries_all` has the same attributes and always lists every package, hidden ones included. Use it only on a dashboard that the recipient won't see.

### Example automation

```yaml
automation:
  - alias: "Notify when package delivered"
    trigger:
      - platform: template
        value_template: >
          {{ state_attr('sensor.parcel_deliveries', 'deliveries')
             | selectattr('delivered', 'eq', true) | list | count > 0 }}
    action:
      - service: notify.mobile_app
        data:
          message: "A package has been delivered!"
```

### Manual refresh

```yaml
service: parcelapp.refresh
```

## Bundled Dashboard Card

The integration ships with the **ParcelApp Card** — a Lovelace card with carrier icons, delivery timeline, and tap-to-expand event history. It is served at `/parcelapp/parcelapp_card.js` and registered as a dashboard resource automatically on startup (storage-mode dashboards; YAML-mode users add the resource manually). No separate install needed.

> **Upgrading from the standalone card?** If you previously installed [parcelapp_card](https://github.com/petergCA/parcelapp_card) through HACS or the Marketplace, remove it there (its dashboard resource entry is removed with it) — the bundled card replaces it.

If the dashboard shows **"Custom element doesn't exist: parcelapp-card"**, make sure you are on v0.2.1 or later (v0.2.0 failed to register the card resource on Home Assistant 2026.7+), restart Home Assistant, and hard-refresh the browser (Ctrl/Cmd+Shift+R).

```yaml
type: custom:parcelapp-card
entity: sensor.parcel_deliveries
```

### Card options

| Option | Default | Description |
|---|---|---|
| `entity` | *(required)* | The `sensor.parcel_deliveries` entity |
| `title` | `"Parcel Deliveries"` | Card header text |
| `hide_delivered` | `false` | Hide delivered items entirely |
| `show_today_only` | `false` | Show only items arriving today |
| `show_icon` | `true` | Show carrier icon |
| `show_description` | `true` | Show package description |
| `show_status` | `true` | Show latest tracking event text |
| `show_timing` | `true` | Show days-until-delivery line |
| `show_events` | `true` | Enable tap-to-expand event timeline |
| `highlight_today` | `true` | Highlight today's deliveries with a colored border |
| `max_items` | *(no limit)* | Maximum number of rows to display |
| `sort` | `"soonest"` | Sort order: `soonest`, `today`, or `carrier` |
| `compact` | `false` | Use compact row height |

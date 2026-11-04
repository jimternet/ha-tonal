# Tonal for Home Assistant

An **unofficial** Home Assistant custom integration that brings your [Tonal](https://www.tonal.com) workout stats into Home Assistant: last workout, weekly totals, streaks and strength scores.

> Not affiliated with or endorsed by Tonal. It uses Tonal's private cloud API, which can change without notice, and using it may be against Tonal's terms of service. Use at your own risk.

## What you get

| Sensor | Notes |
|---|---|
| Last workout | Title as state; type, start/end time, sets, % complete as attributes |
| Last workout time / volume / duration / reps | |
| Workouts this week, Volume this week | Week starts Monday, local time |
| Total workouts, Total volume | Lifetime |
| Current streak, Best streak | Weekly streaks |
| Strength score: overall, upper body, lower body, core | |
| Per-muscle strength (back, biceps, chest, ...) | 10 sensors, **disabled by default**. Enable them in the entity list |

The integration polls the cloud every 30 minutes and uses read-only (GET) requests. Each poll is one small profile request. Workouts and strength scores are fetched again only when your workout count changes (plus every 6 hours as a fallback), which comes to about 60 requests a day.

## Installation

### Option A: HACS (recommended)
1. Install [HACS](https://hacs.xyz/docs/use/) if you don't have it.
2. In Home Assistant, open **HACS** → ⋮ (top right) → **Custom repositories**.
3. Add `https://github.com/jimternet/ha-tonal` with type **Integration**, then click **Add**.
4. Search HACS for **Tonal**, open it and click **Download**.
5. **Restart Home Assistant** (Settings → System → ⋮ → Restart).

### Option B: Manual
1. Download this repo (Code → Download ZIP) and unzip it.
2. Copy the `custom_components/tonal` folder into your Home Assistant config directory so you end up with `config/custom_components/tonal/manifest.json`.
   (Use the File editor, Studio Code Server or Samba add-on, or `scp` if you have SSH.)
3. **Restart Home Assistant**.

### Set it up
1. Go to **Settings → Devices & services → Add integration**.
2. Search for **Tonal** and sign in with your Tonal email and password.
3. A "Tonal (your username)" device appears with the sensors above.

If Tonal rejects your login later (for example after a password change), Home Assistant shows a **Repair / Re-authenticate** prompt. The integration stops polling until you sign in again, so it never keeps retrying a bad password.

## Privacy and security
- Your email and password go only to Tonal's own login server (`tonal.auth0.com`) over HTTPS.
- Home Assistant stores the password and a refresh token in its config storage (`.storage/core.config_entries`), which is not encrypted. Normal polling uses the refresh token; the password is a fallback for when the token stops working. Treat your HA backups accordingly.
- Nothing is sent anywhere else.

## Example automation
```yaml
automation:
  - alias: "Congrats after a Tonal workout"
    trigger:
      - platform: state
        entity_id: sensor.tonal_last_workout_time
    condition:
      - condition: template
        value_template: "{{ trigger.from_state.state not in ['unknown', 'unavailable'] }}"
    action:
      - service: notify.notify
        data:
          message: >
            Nice! {{ states('sensor.tonal_last_workout') }}:
            {{ states('sensor.tonal_last_workout_volume') }} lb lifted.
```
(Entity IDs depend on your device name. Check yours under Settings → Entities.)

## Testing your login outside HA
```bash
python3 -m venv .venv && .venv/bin/pip install aiohttp
.venv/bin/python tools/live_login_test.py   # prompts for email/password; prints no tokens
```

## API notes
See [docs/API.md](docs/API.md).

## License
MIT

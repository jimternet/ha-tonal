# Tonal cloud API notes

Unofficial. Observed from Tonal app 8.40.0 and from live read-only requests against my own account. Tonal may change any of this.

## Auth
- `POST https://tonal.auth0.com/oauth/token` with JSON `{grant_type: "password", client_id, username, password, scope: "openid profile email offline_access"}`. The client_id is the mobile app's public Auth0 client.
- Refresh: same URL with `{grant_type: "refresh_token", client_id, refresh_token}`. Verified live.
- API calls: `Authorization: Bearer <id_token>`, base URL `https://api.tonal.com/v6`.

## Pagination
Send request headers `pg-offset` and `pg-limit` (100 max). The total comes back in the `pg-total` response header.
`workout-activities` is returned **oldest first**, so to get the newest N, fetch offset `pg-total - N`.

## Endpoints used by this integration (all GET)
| Path | What |
|---|---|
| `/users/userinfo` | user id, basic profile |
| `/users/{id}/profile` | totalWorkouts, totalVolume, currentStreak{currentStreak, maxStreak, ...} |
| `/users/{id}/workout-activities` | workouts: workoutTitle, beginTime, endTime, totalDuration, totalVolume, totalReps, totalSets, ... |
| `/users/{id}/strength-scores/current` | 4 region rows (Upper Body/Lower Body/Core/Overall) + familyActivity[] per muscle |

## Seen in the app but not yet modelled
`/users/{id}/strength-scores/history`, `/muscle-readiness/current`, `/weekly-target/statistics`, `/statistics/totals`, `/streaks/current`, `/calendar`, `/program-enrollment/current`, `/achievements/recent`.

## Live machine state
Not available over REST. The app only gets live data through Smart View (WebRTC to the machine, set up via cloud signaling), which this integration does not use.

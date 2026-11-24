# الببغاء — Order Notifications Runbook

Story 5.3 / FR-19 / NFR-11 / DR-3. **بالعربية:** كل طلب جديد يُعلن عن نفسه بثلاث
طرق خلال دقيقة واحدة: صوت على الجهاز، وإشعار مدفوع (push) عبر ntfy، ورسالة
بريد إلى صندوق الدار. الثلاثة تعمل من الخادم، لا من تبويب مفتوح في المتصفح؛ فإن
أُغلق الجهاز أو نام الموظف، يبقى الطلب في السجل وصوته يصل.

**English:** the parrot. One order commit — web, WhatsApp or phone — durably
queues a minimized ntfy push (sound + banner) and an email through the Story-2.7
SMTP queue with retry. Both legs are server-side and independent of any open
tab. The push carries the order id and the plain Arabic «طلب جديد»; customer
details are read from the Ledger, never broadcast.

## The three channels (القنوات الثلاث)

| Channel | Mechanism | Where it lands | Retry |
| --- | --- | --- | --- |
| **Sound** | ntfy priority 5 (`rotating_light` tag) | The shop tablet/phones with the `orders` topic subscribed | The push's own retry |
| **Push** | `POST` to the ACL-protected `orders` topic, server-side | Every enrolled staff device | 3 attempts, then an honest failure in `jobs` |
| **Email** | Story-2.7 `queue_email` → SMTP mailbox | The shop's own mailbox (`DALFK_ORDER_ALERT_EMAIL`, else `DALFK_SMTP_FROM`) | 3 attempts via the email worker |

The two legs are queued **in the transaction that creates the order**
(`services/parrot.queue_order_alert` is called from `orders.create_order` for
every source). A channel with no configuration queues nothing — local
development never invents a job that cannot succeed.

## The ACL (من يستطيع النشر والقراءة)

ntfy runs with `NTFY_AUTH_DEFAULT_ACCESS=deny-all`: an unauthenticated
subscribe or publish is refused with **403**. Exactly one topic is open, and
only to the `orders` user:

```bash
# what the stack role already runs
/srv/dalfk/ntfy-provision.sh
#   ntfy user add orders
#   ntfy access orders orders read-write
#   ntfy access everyone uptime write-only     # the free uptime prober only
#   ntfy access orders uptime read-only
```

- The app publishes from inside the compose network as the `orders` user
  (`DALFK_NTFY_BASE_URL=http://ntfy:80`, credentials in `/srv/dalfk/.env`).
- **Staff devices** subscribe with **per-device** access tokens issued at
  enrollment — never the shared service token. A lost phone is revoked without
  touching anyone else's.
- Grafana's `dalfk-alerts` contact point and the external uptime prober ride
  the same ntfy subsystem (Grafana posts to `orders`, the prober to the
  write-only `uptime` topic): one notification subsystem, several uses.

### Enroll a device (تسجيل جهاز)

On the droplet, one command per phone/tablet:

```bash
/srv/dalfk/ntfy-enroll-device.sh shop-tablet
/srv/dalfk/ntfy-enroll-device.sh chafika-phone --rotate   # lost or replaced
```

- The token is written to `/etc/dalfk/ntfy-tokens/<label>.token` (0600) and
  printed once for the ntfy app.
- In the ntfy app: server `https://<domain>/ntfy/`, topic `orders`, then paste
  the token as the access token. Never share one token between two devices.
- `--rotate` removes the old label's token and issues a new one. If the label
  was enrolled by hand, remove it explicitly:

```bash
docker compose -f /srv/dalfk/compose.yaml exec ntfy ntfy token list
docker compose -f /srv/dalfk/compose.yaml exec ntfy ntfy token remove dalfk-shop-tablet
```

## The 60-second measurement — NFR-11 (القياس)

Run this before R2 ships (Story 5.10 attaches the evidence). Ten consecutive
test orders, one minute, three channels:

1. Put the shop tablet in front of you, ntfy open on the `orders` topic.
2. Create **10 orders** in a row from any mix of sources (the quick-add row is
   fine; a `source=web` order uses the same code path when Story 5.5 lands).
3. Note `t0` at the first commit. For each order record when the **sound**,
   the **push banner**, and the **email** appear.
4. PASS only when all three channels delivered for all ten orders within 60
   seconds of each order's creation. Any miss is a failure: check
   `docker compose logs ntfy app`, then the `jobs` table
   (`kind IN ('push','email')`, `status`, `attempts`, `error_message`).
5. Attach the table below to the R2 launch checklist beside the CNDP prior
   declaration. R2 does not ship without it.

| # | Created at | Sound (s) | Push (s) | Email (s) | ≤ 60 s |
| --- | --- | --- | --- | --- | --- |
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |
| 6 | | | | | |
| 7 | | | | | |
| 8 | | | | | |
| 9 | | | | | |
| 10 | | | | | |

The automated half lives in `server/tests/test_parrot.py`: ten consecutive
orders land on a real local HTTP endpoint and in a captured mailbox, with the
whole run asserted under 60 seconds and the payload asserted minimized.

## Privacy (DR-3)

- The push body is minimized: `topic`, `title`, `message` («طلب جديد»),
  `order_id`, `priority`, `tags`. No name, phone, city, note, title or total.
- The email carries the order id, source, book lines and computed total so the
  preparer can act; it deliberately omits the customer's name, phone, city and
  note — the Ledger holds those, behind the session gate.
- Changing the payload is a privacy decision, not a copy tweak: extend the
  test's allowed-key set only together with a DR-3 review.

## When something does not arrive (ماذا تفعل)

| Symptom | First move |
| --- | --- |
| No sound, no push, email fine | Tablet: is `orders` subscribed with the device token? `ntfy token list`; re-enroll with `--rotate`. |
| Push fine, email missing | `docker compose logs app \| grep email`; check `DALFK_SMTP_*` and `DALFK_ORDER_ALERT_EMAIL`; the `jobs` row carries the Arabic retry line. |
| Nothing at all for a new order | The app was started without ntfy credentials: check `/srv/dalfk/.env` for `DALFK_NTFY_BASE_URL`/`DALFK_NTFY_ORDERS_USER` and restart `app`. |
| ntfy answers 403 | The publish/subscribe used no credentials, or the user lost its ACL; re-run `/srv/dalfk/ntfy-provision.sh`. |
| Old phone still receives after a replacement | Its token was not revoked: `ntfy token remove dalfk-<label>` and re-enroll. |

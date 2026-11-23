# استعادة الوصول — دليل المالك والفريق

# Owner & Staff Recovery Runbook

Story 2.7 / FR-13 / SC-4. Every path below is owner- or manager-runnable with
**zero developer involvement**. Keep this page accessible on the counter tablet.

---

## العربية

### ١. المالك: رابط البريد السحري (المسار المعتاد)

1. افتح صفحة دخول الإدارة: `/admin/`.
2. اختر «نسيت رمز المالك؟».
3. اكتب اسم حساب المالك واضغط «أرسل رابط الاستعادة».
4. تصل رسالة إلى بريد المالك المسجّل؛ افتح الرابط خلال **١٥ دقيقة**.
5. الرابط يعمل **مرة واحدة** ويكفي لفتح جلسة عادية. بعد الدخول، غيّر ما يلزم من إعدادات الحساب.

لا تظهر أي رسالة تكشف وجود الحساب أو عدمه؛ الجواب واحد دائمًا.

### ٢. المالك: مهلة SSH عند تعذّر البريد

على الخادم، من جذر المستودع:

```bash
./deploy/scripts/reset_owner.sh --name owner --disable-totp
```

أدخل كلمة المرور الجديدة مرتين. الأمر يعيد تفعيل الحساب، يرفع القفل، يبطل أي
رابط استعادة معلّق، ويعطّل رمز Google Authenticator حتى تسجّل هاتفًا جديدًا.
لإبقاء الرمز الحالي، احذف `--disable-totp`.

ثم سجّل الدخول باسم المالك وكلمة المرور، وأعد تسجيل الرمز إن أردت.
لإصلاح عنوان البريد المسجّل أضف `--email owner@example.com` إلى الأمر.

### ٣. الموظف: هاتف مفقود أو حساب مقفل

لا بريد للموظفين. يطلب الموظف من **مدير** (`can_manage_users`) فتح
«حسابات الفريق» ثم «أعد إصدار رمز الدخول» لحسابه. يتوقف رمز الهاتف القديم
فورًا، ويُعرض رمز QR جديد مرة واحدة ليمسحه على هاتفه.

رسالة القفل تعرض هذا المسار بالعربية؛ ولا تحتاج أي مطوّر.

### ٤. سجل الإثبات (SC-4)

| المسار | نُفِّذ؟ | التاريخ | من نفّذه |
|---|---|---|---|
| رابط البريد السحري | ☐ |  |  |
| أمر SSH لإعادة تعيين المالك | ☐ |  |  |
| إعادة إصدار QR من المدير | ☐ |  |  |

---

## English

### 1. Owner — emailed magic link (normal path)

1. Open the admin login at `/admin/`.
2. Choose «نسيت رمز المالك؟» ("forgot the owner code?").
3. Enter the owner account name and submit.
4. Open the email sent to the owner's registered mailbox **within 15 minutes**.
5. The link works **once** and signs you into a normal session.

The response is deliberately identical whether or not the account exists.

### 2. Owner — SSH fallback when email is unavailable

From the repository root on the server:

```bash
./deploy/scripts/reset_owner.sh --name owner --disable-totp
```

Enter the new password twice. It re-activates the account, clears any lock,
invalidates pending magic links, and (with `--disable-totp`) removes the old
authenticator secret so the password alone works until re-enrollment. Omit the
flag to keep TOTP. To repair the registered mailbox add
`--email owner@example.com` to the command.

### 3. Staff — lost phone or lockout

Staff have no recovery email. A manager (`can_manage_users`) opens
«حسابات الفريق» → «أعد إصدار رمز الدخول» for that account. The old phone's
codes stop working immediately and a fresh one-time QR appears for the new
phone. The Arabic lockout message states this path.

### 4. SC-4 evidence

Record each path in the table above with the date and the person who ran it.
Attach this page to the R1 launch-checklist evidence (Story 4.6).

# Backend and sign-in security checklist

Use this checklist before you publish an app that sends data to a backend.
It covers sign-in with Google, Supabase, Firebase, and any REST API.

## 1. Know what other people can read

An APK is a zip file. Anyone can unzip it and read the strings in it.
A project file (`.aia`) is also a zip file, and it holds the blocks and Designer values.
So keep these rules in mind:

- A key, password, or token in a Designer property or a block text is public.
- A key, password, or token typed into a `Web` header block is public.
- Obfuscation does not make a secret safe.
- Only the `SecureStorage` component encrypts values. It keeps them safe at rest on
  the phone, but it cannot hide a key that your code already contains.

## 2. Never put these in the app

- A Supabase `service_role` key or a Postgres password.
- A Firebase Admin SDK service account JSON.
- A Google OAuth client secret.
- An AI service secret key (ChatBot or others).
- A server API key that is not limited to your app or domain.

These values belong on a server that you control. The app should talk to your server,
and your server talks to the service with the secret.

## 3. Keys that are safe to ship

Some keys are meant for client apps. They only work when your backend rules protect the data.

- Supabase `anon` key: safe only when Row Level Security (RLS) is on for every table.
- Firebase API key and project ID: safe only with Security Rules that deny by default.
- Google OAuth web client ID (for Sign-In): safe. The client secret is not needed and
  must stay off the app.

## 4. Verify every token on the server

The app gets a token after sign-in. The token is not proof until your server checks it.

- **Google Sign-In ID token:** check the signature, the `aud` (client ID), the `iss`,
  the expiry, and the email. You can use Google's tokeninfo endpoint for a quick test or
  a Google Auth library on your server. Then look up the user by `sub`.
- **Firebase ID token:** verify it with the Firebase Admin SDK. It checks the signature,
  expiry, and audience.
- **Supabase session token:** Supabase checks the JWT on every request when RLS is on.
  For your own server, check the JWT and the user ID before you trust it.
- Never trust a value from the app such as "isAdmin = true". Read the role from your
  database on the server.

## 5. Protect the data rules

### Supabase

- Turn on RLS for every table in the `public` schema.
- Write one policy per action (select, insert, update, delete) with `auth.uid()`.
- Do not use a policy that is always true for user data.
- Set Storage bucket policies too.
- Test with two accounts: account B must not read or change account A rows.

### Firebase

- Start from `allow read, write: if false;` and add the smallest rules you need.
- Check `request.auth != null` and `request.auth.uid == userId` in rules.
- Use the Firebase console rules simulator with signed-in and signed-out users.
- Test that a signed-out user cannot read or write data.

## 6. Keep tokens safe on the phone

- Use `SecureStorage` for tokens and secrets saved at run time.
  `Save(key, value)`, `Get(key, defaultValue)`, `HasKey(key)`, `Remove(key)`,
  `Clear()`, `Keys()`.
- On Android 6.0 and newer, `SecureStorage` encrypts values with AES-256-GCM and a key
  in the Android Keystore. On older Android versions values are saved without encryption.
- Do not put tokens in `TinyDB`, in labels, or in log output.
- When the user signs out, remove the token from `SecureStorage` and clear the app state.
- If your server gives a token lifetime, save it with `Session.SaveSessionFor(token, userId, lifetimeSeconds)`.
  Then `IsSignedIn` and `Restore` return false after that time, and `GetToken` returns empty text. Check `IsExpired` in the app, get a new token from the server, and save it again. The expiry check does not refresh the token by itself.
- If the backend can revoke sessions, revoke the token on sign-out too.

## 7. Limit what each key can do

If a key must stay in the app (for example a map or API key), limit it.

- Google Cloud API keys: limit by Android package name and SHA-1 certificate, or by
  HTTP referrer for web keys.
- Do not reuse one key for many apps. Use one key per app.
- Set quotas or billing limits so a copied key cannot cost much.
- Rotate keys if you think one leaked.

## 8. Test before you publish

1. Sign in as user A, save data, sign out. Try to read that data while signed out: it
   must fail.
2. Sign in as user B and try to open user A's data by ID: it must fail.
3. Use an expired or edited token against your server: it must fail.
4. Clear the app data, open the app again, and check that the user must sign in again.
5. Unzip the release APK and the `.aia` file. Search for "secret", "service_role",
   "password", and your key names. You must find none.
6. Look at your network log (for example with a proxy) while signing in. Check that the
   app sends only the token it received, not a password or a secret key.
7. For Google Sign-In, test with a test account. The emulator needs a test account too.

## 9. Sign-in components in App Inventor-NEXT

- `SecureStorage` (patch 0080) stores tokens with Android Keystore encryption.
- `Web` can send a token in a header with the global `RequestHeaders` list, for example
  `["Authorization", "Bearer <token>"]`, or as an API key header. Use
  `GetWithHeaders(url, headers)` or `PostTextWithHeaders(url, text, headers)` to send headers
  for one request without changing `RequestHeaders`. Use the `GotResponseHeaders` event to
  read the response headers.
- Google Sign-In, Firebase Auth, and Supabase components are not part of the core yet.
  Use `Web` and a backend you trust until those components exist.
- The editor's own account is only for the local editor. It is not an app sign-in system.

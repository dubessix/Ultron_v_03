# Local transport security — design and open gate

**Status: design only, not an authentication implementation or security audit.** Current REST APIs and WebSocket event channels are not authenticated. `localhost`, CORS, a browser session ID, source filtering in React and the new unique WebSocket connection key are **not authentication**. The app is currently suitable only for a trusted single-user machine, and should not be exposed to untrusted networks. Existing APIs, event/log/dashboard channels, browser extension and experimental mini must all be considered together.

## Threat boundaries

- A remote website may try cross-site HTTP, form submissions, DNS rebinding or WebSocket connections to a local service. Origin restrictions help against some browser attacks, but are not authentication and do not protect all clients or originless programs.
- Another untrusted local OS account/process may connect, spoof, replay or inspect a service. Operating-system ACLs and credential distribution matter. A secret stored in browser-delivered JS is not a secret.
- A malicious program already running as the same operating-system user, compromised browser/extension, or XSS can often read that user's files/tokens or act with that user's authority. Do not promise protection from those threats based on a local bearer token alone.
- Current action/history event metadata can leak session/tool identifiers. Other channels and existing APIs may expose more. A session identifier is for correlation, not authorization. Approvals must be bound to the authenticated principal and exact action as well as the session.

## Required design decisions before enabling a secure-by-default local mode

1. Inventory every entry point: REST including static bootstrap, chat/events/log/dashboard/browser WebSockets, extension pairing, scripts, mini companion, launcher, health checks and any alternative startup. Map how each binds ports and authorizes capabilities. Define what remains intentionally public, if anything.
2. Choose a coherent transport and trusted bootstrap. Evaluate an OS-owned Unix socket in a user-private runtime directory for local processes plus a deliberately paired browser bridge, or a carefully designed loopback HTTP gateway with explicit provisioning. Test the actual Arch/XFCE/browser/extension use cases; do not silently break cloud/Codespaces deployments.
3. Specify token creation, owner-only storage permissions, delivery to the trusted UI/extension, one-time pairing, browser cookie/CSRF/origin/host protections, expiration, rotation, restart, logout/revocation and safe error behaviour. Never expose the credential through an unauthenticated local bootstrap endpoint, URL/query string, logs, source bundle, shell history or process arguments. Token security alone cannot stop malicious same-user code.
4. Define WebSocket authentication at handshake and per-client/session subscriptions. Session-scope event delivery on the server, but do not treat possession of a session ID as proof of entitlement. Maintain reminder delivery and reconnect semantics, with no cross-session progress or speech.
5. Make authentication fail closed when the secure mode is selected. Do not silently downgrade on a missing token or error. Keep any legacy/remote compatibility mode clearly separate, explicitly opted in and labelled as unauthenticated. Document migration and rollback before changing defaults.
6. Add adversarial tests for absent/wrong/expired/revoked credentials, remote and hostile origin/host, cross-origin forms/CSRF, WebSocket upgrade, unauthorized sessions, local account file permissions, duplicate/replayed messages, concurrent tabs, secure startup/restart, denial/cancellation, plugin and extension compatibility. Test real browser and Arch/XFCE behavior. A pen test/review and scope limits must be documented; tests alone are not proof of security.

## Current implementation milestones, not a completed security gate

- Action history stores minimal metadata and is best effort, not an audit log; it is accessible via an unauthenticated endpoint.
- Event connection keys are unique internally to avoid one dashboard tab replacing another; this provides no access control. Broadcast events still go to the shared channel, with client-side session filtering.
- Native-agent pending actions can be correlated to subsequent confirmed execution or denial when binding succeeds. Legacy/unbound approvals, direct tools and other routes do not all provide that lifecycle. A claim and reported status do not independently prove downstream resource state.
- Real-device/user-provider review, full lifecycle coverage, authenticated IPC and end-to-end access-control tests remain blocking items.

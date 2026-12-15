// A reply must never cut a work narration mid-word.
//
// While Ultron works he narrates ("Processing a web search"). When the answer
// arrives, the reply waits for that short narration to finish instead of
// stopping it — otherwise the owner hears exactly the "ruk ruk kar bolta hai"
// fragment this project already fixed for replies. A stalled narration must
// not stall the answer either, so the wait is capped.

export const NARRATION_WAIT_MS = 2500;

export function waitForNarration(narration, capMs = NARRATION_WAIT_MS) {
  if (!narration) return Promise.resolve();
  return new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve();
    };
    const timer = setTimeout(finish, capMs);
    Promise.resolve(narration).catch(() => {}).then(finish);
  });
}

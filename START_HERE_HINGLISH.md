# Ultron + Zora — start here (tested work in progress)

**Yeh final production release nahi hai.** Automated tests pass hue, lekin live Groq, real Arch/XFCE, microphone aur complete security audit abhi pending hain. Source ZIP download karke pehle backup lo; existing `.env`, config, memory, databases aur data ko overwrite mat karo. Archive mein aapke personal runtime data/dependencies nahi hain.

## Arch + XFCE par pehla setup

Fresh installation ke liye `docs/ARCH_XFCE_GUIDE.md` padho. Ismein Arch packages, virtual environment, dependency installation, setup aur `./start_ultron.sh` ke commands hain. Package installation internet aur sudo maang sakti hai; Python/dependency compatibility machine par verify karni hogi. Provider key apne PC ke private `.env` mein locally set karna; key kisi ko share mat karna. Setup ke baad kisi private cheez ke bina typed chat se start karo.

## Important safety

- Local HTTP/WebSocket API abhi **unauthenticated** hai. Untrusted network par expose mat karo; loopback bhi malicious local apps se protection nahi hai. Current defaults broad file/shell access rakhte hain. Untrusted machine ya important data par use mat karo.
- Screenshot/vision sensitive images ke liye use mat karo: registry-based hash and approval checks ka mocked coverage hai, but direct internal bypass possible hai, visual preview nahi hai aur complete audit nahi hua. Gemini ko analysis ke liye image bheji jaati hai.
- Memory: some meaningful conversation turns automatically episodic memory mein ja sakte hain. New prompt instructions opt-in ki taraf hain but complete code-enforced opt-in nahi; delete karne se backups/history bhi delete hone ki guarantee nahi.
- Prompt-based tool selection/permissions actual model, configured policy aur environment par depend karta hai. Kisi bhi risky operation ka exact scope aur result review karo. Timeout ke baad state check kiye bina repeat na karo.

## Kya check hua

Backend 1428 passed, 1 skipped, 263 subtests; frontend 189 passed. All 83 registered tool classes ke load/schema/universal-dispatch contracts tested, **not execution of each tool**. These are sandbox/mocked checks, not a live-provider or real-XFCE certification. Hindi/Hinglish tool hints kuch common cases cover karte hain, full understanding guarantee nahi.

`TOOL_CATALOG_EXAMPLES_HINGLISH.md`: tool examples aur expected behavior. `P3_P8_DEVELOPMENT_STATUS.md`: detailed test evidence aur unfinished work. Settings ka existing basic panel hai; complete settings hub aur secure credential-management UI abhi pending hain.

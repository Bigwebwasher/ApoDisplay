// Refresh the session only while the administrator interacts with the page.
(() => {
    const timeout = Number(document.currentScript.dataset.idle) * 1000;
    let active = Date.now(), sent = active;
    const touch = () => { active = Date.now(); };
    for (const event of ['pointerdown','keydown','scroll'])
        window.addEventListener(event,touch,{passive:true});
    setInterval(async () => {
        if (Date.now() - active >= timeout) {
            location.replace('/login');
        } else if (active > sent) {
            sent = active;
            try {
                const res = await fetch('/activity',{signal:AbortSignal.timeout(5000)});
                if (res.redirected) location.replace('/login');
            } catch { sent = 0; }
        }
    }, 30000);
})();

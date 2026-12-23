const q = s => document.querySelector(s);
async function update() {
    try {
        const res = await fetch('/status' + (q('#metrics') ? '?metrics=1' : q('#kiosk') ? '?kiosk=1' : ''), {signal:AbortSignal.timeout(4500)});
        if (res.redirected) return location.assign('/login');
        const status = await res.json();
        q('#viewers').textContent = status.viewers.join('  |  ') || 'Keine aktive Anzeige gemeldet';
        if (q('#kiosk')) {
            const kiosk = status.kiosk;
            const labels = {active:'Läuft', inactive:'Gestoppt', activating:'Startet',
                deactivating:'Wird gestoppt', failed:'Fehler'};
            q('#kiosk-state').textContent = kiosk ?
                (labels[kiosk.active] || 'Unbekannt') + ' · Autostart ' + (kiosk.enabled ? 'an' : 'aus') :
                'Kioskstatus nicht verfügbar';
            if (kiosk) {
                const button = q('#kiosk [value^="autostart"]');
                button.value = kiosk.enabled ? 'autostart off' : 'autostart on';
                button.textContent = kiosk.enabled ? 'Autostart ausschalten' : 'Autostart einschalten';
            }
        }
        if (q('#metrics')) {
            q('#metrics').replaceChildren();
            for (const [label, value] of Object.entries(status.metrics)) {
                const dt = document.createElement('dt'), dd = document.createElement('dd');
                dt.textContent = label;
                dd.textContent = value;
                q('#metrics').append(dt,dd);
            }
        }
    } catch { q('#viewers').textContent = 'Verbindung unterbrochen'; }
    setTimeout(update,3000);
}
update();
for (const b of document.querySelectorAll('[data-confirm]'))
    b.onclick = () => confirm(b.dataset.confirm);
if (q('#demo')) {
    const logo = q('#demo img');
    function preview() {
        q('#demo').className = q('[name=corner]').value;
        logo.style.width = q('[name=size]').value + '%';
        logo.hidden = !q('[name=visible]').checked || !logo.getAttribute('src');
    }
    let temporary;
    const original = logo.getAttribute('src');
    q('[name=logo]').onchange = e => {
        const file = e.target.files[0];
        q('output').textContent = file?.name || (original ? 'Logo gespeichert' : 'Noch kein Logo');
        if (temporary) URL.revokeObjectURL(temporary);
        if (file) {
            temporary = URL.createObjectURL(file);
            logo.src = temporary;
            q('[name=visible]').checked = true;
        } else if (original) logo.src = original;
        else logo.removeAttribute('src');
    };
    q('.stack').onchange = preview;
    preview();
}
window.onpageshow = e => { if (e.persisted) location.reload(); };

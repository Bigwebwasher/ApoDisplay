const q = s => document.querySelector(s);
const phases = {
    checking:'GitHub wird nach stabilen Versionen durchsucht …',
    confirming:'Freigabe wird erneut geprüft …',
    download:'Update wird heruntergeladen und geprüft …',
    checked:'Prüfsumme stimmt. Installation wird vorbereitet …',
    backup:'Programmdaten und Medien werden gesichert …',
    install:'Update wird installiert …',
    restart:'Dienste werden gestartet …',
    verify:'Funktionstest läuft …',
    rollback:'Vorheriger Stand wird wiederhergestellt …',
    restored:'Vorheriger Stand wiederhergestellt.'
};
const steps = ['confirming','download','checked','backup','install','restart','verify'];
let release = {}, sending = false, change = 0;
const panel = q('#software');
function renderRelease(info) {
    if (!panel || !info) return;
    const {phase, installed, target, checked, notes, error, enabled} = info;
    const busy = Boolean(phases[phase]);
    const offered = phase === 'available';
    const reload = panel.dataset.version && panel.dataset.version !== installed && phase === 'done';
    if (!panel.dataset.version) panel.dataset.version = installed;
    release = info;
    q('#installed').textContent = installed;
    q('#available').textContent = target && target !== installed ? target : '–';
    q('#checked').textContent = checked ? new Date(checked*1000).toLocaleString('de-DE') : 'Noch nicht geprüft';
    q('#update-dot').hidden = !offered;
    const message = q('#update-message');
    message.classList.toggle('failed', Boolean(error) || !enabled);
    message.textContent = !enabled ? 'Updatedienst nicht erreichbar.' : error || phases[phase] ||
        ({available:'Ein Update ist verfügbar.',current:'ApoDisplay ist aktuell.',
          done:'Update erfolgreich installiert.'}[phase] || 'GitHub wird erst beim Klick auf „Nach Updates suchen“ kontaktiert.');
    const progress = q('#update-progress');
    progress.hidden = !busy;
    if (steps.includes(phase)) progress.value = steps.indexOf(phase)+1;
    else progress.removeAttribute('value');
    q('#release-details').hidden = !offered || !notes;
    if (q('#release-details pre').textContent !== (notes || ''))
        q('#release-details pre').textContent = notes || '';
    q('#software [value=check]').disabled = !enabled || busy || sending;
    q('#software [value=install]').hidden = !offered || !enabled;
    q('#software [value=install]').disabled = sending;
    if (reload) location.reload();
}
if (panel) q('#software form').onsubmit = async event => {
    event.preventDefault();
    const action = event.submitter?.value;
    if (!action || sending) return;
    if (action === 'install' && !confirm('ApoDisplay '+release.target+' installieren? Vor der Installation wird eine Sicherung erstellt. Anzeige und Verwaltung sind kurz unterbrochen.')) return;
    const data = new FormData(event.target);
    data.set('action',action);
    if (action === 'install') {
        data.set('target',release.target);
        data.set('digest',release.digest);
    }
    sending = true;
    change++;
    renderRelease(release);
    try {
        const res = await fetch('/software',{method:'POST',body:data,signal:AbortSignal.timeout(8000)});
        if (res.redirected) return location.assign('/login');
        const info = await res.json();
        if (!res.ok) return alert(info.error || 'Bitte Status erneut prüfen.');
        release = info;
    } catch {
        release = {...release, error:'Verbindung unterbrochen. Status wird erneut geprüft …'};
    } finally {
        sending = false;
        renderRelease(release);
    }
};
async function update() {
    const revision = change;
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
            if (!sending && change === revision) renderRelease(status.software);
            q('#metrics').replaceChildren();
            for (const [label, value] of Object.entries(status.metrics)) {
                const dt = document.createElement('dt'), dd = document.createElement('dd');
                dt.textContent = label;
                dd.textContent = value;
                q('#metrics').append(dt,dd);
            }
        }
    } catch {
        q('#viewers').textContent = 'Verbindung unterbrochen';
        if (panel && phases[release.phase])
            q('#update-message').textContent = 'Verbindung unterbrochen. Die Seite verbindet sich automatisch wieder …';
    }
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

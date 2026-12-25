'use strict';

const $ = selector => document.querySelector(selector);
const rows = $('#rows');
const entries = () => [...rows.querySelectorAll('.entry')];
const enabled = row => row.querySelector('.toggle').ariaChecked === 'true';
const offers = JSON.parse($('#catalog').textContent);
const slot = row => row?.dataset.kind === 'offers';
const playable = row => enabled(row) && (!slot(row) || offers.length);
const active = () => entries().filter(playable);
let lastOffer;
function drawOffer(){
    const choices = offers.filter(sku => sku !== lastOffer);
    lastOffer = choices[Math.floor(Math.random()*choices.length)] || offers[0];
}
const duration = row => Number(row.dataset.seconds);
const video = $('#art video');
const pages = row => Number(row.dataset.pages);
const film = row => row.dataset.kind === 'video';
const undo = [];
let page = 1;
let selected = entries().find(row => "#" + row.id === location.hash) || active()[0] || entries()[0];
let playing = false;
let elapsed = 0;
let started = 0;
let saving = false;

function clock() {
    if (!selected) return;
    $('#time').textContent = Math.floor(elapsed) + ' / ' + duration(selected) + ' Sek.';
    $('#progress').style.width = 100 * elapsed / duration(selected) + '%';
}

function render() {
    const all = entries();
    const visible = active();
    const total = visible.reduce((n, row) => n + duration(row) * pages(row), 0);
    $('#summary').textContent = visible.length + ' von ' + all.length +
        ' aktiv · ' + total + ' Sek. pro Durchlauf';
    all.forEach((row, i) => {
        row.classList.toggle('chosen', row === selected);
        row.querySelector('.pick').ariaPressed = String(row === selected);
        const label = {image:'Bild', pdf:'PDF (' + pages(row) + ')', video:'Video'}[row.dataset.kind];
        row.querySelector('small').textContent = slot(row)
            ? (offers.length ? 'Zufall · ' + offers.length + ' verfügbar' : 'Keine Angebote · wird übersprungen')
            : label + (enabled(row) ? ' · Eingeblendet' : ' · Ausgeblendet');
        row.querySelector('.duration').disabled = film(row);
        row.querySelector('.toggle span').textContent = enabled(row) ? 'An' : 'Aus';
        row.querySelector('.duration').textContent = duration(row) + (pages(row) > 1 ? ' s/Seite' : ' Sek.');
        row.querySelector('[data-action=up]').disabled = i === 0;
        row.querySelector('[data-action=down]').disabled = i === all.length - 1;
    });
    $('#undo').disabled = !undo.length;
    document.querySelectorAll('.controls button').forEach(button => button.disabled = !visible.length);
    $('#play').textContent = playing ? 'Ⅱ' : '▶';
    $('#play').ariaLabel = playing ? 'Pause' : 'Abspielen';
    $('#details').hidden = !selected;
    $('#art img').hidden = !selected;
    $('#art span').hidden = !!selected;
    if (!selected) {
        $('#time').textContent = '';
        $('#progress').style.width = '0';
        return;
    }
    const src = '/image/' + selected.dataset.id + (page > 1 ? '-' + page : '');
    video.hidden = !film(selected);
    const frame = $('#art iframe');
    frame.hidden = !slot(selected) || !offers.length;
    $('#delete').hidden = slot(selected);
    $('#manageOffers').hidden = !slot(selected);
    $('#art img').hidden = film(selected) || slot(selected);
    $('#art span').hidden = !slot(selected) || !!offers.length;
    $('#art span').textContent = 'Keine Angebote verfügbar';
    $('.adjust').hidden = film(selected);
    $('#durationLabel').textContent = pages(selected) > 1 ? 'Sek. pro Seite' : 'Dauer in Sek.';
    if (film(selected)) {
        const path = '/video/' + selected.dataset.id;
        if (video.getAttribute('src') !== path) {
            video.poster = src;
            video.src = path;
        }
        if (playing) video.play().catch(() => {
            if (video.getAttribute('src') === path && !video.hidden && playing) {
                playing = false;
                $('#note').textContent = 'Video konnte nicht abgespielt werden.';
                render();
            }
        });
        else video.pause();
    } else {
        video.pause();
        if (slot(selected)) {
            if (!lastOffer) drawOffer();
            if (lastOffer) {
                const url = '/angebote/folie/' + lastOffer;
                if (frame.getAttribute('src') !== url) frame.src = url;
            }
        } else if ($('#art img').getAttribute('src') !== src) $('#art img').src = src;
    }
    $('#name').textContent = selected.querySelector('b').textContent;
    $('#position').textContent = slot(selected) && !offers.length ? 'Wird übersprungen' : enabled(selected)
        ? 'Position ' + (visible.indexOf(selected) + 1) + ' von ' + visible.length
        : 'Ausgeblendet · nur Vorschau';
    if (pages(selected) > 1) $('#position').textContent += ' · Seite ' + page + ' von ' + pages(selected);
    $('#seconds').value = duration(selected);
    $('#minus').disabled = duration(selected) <= 1;
    $('#plus').disabled = duration(selected) >= 3600;
    clock();
}

function select(row, play = false, number = 1) {
    page = number;
    if (slot(row)) drawOffer();
    if (video.readyState) video.currentTime = 0;
    selected = row;
    playing = play;
    elapsed = 0;
    started = performance.now();
    render();
}

function move(step) {
    const visible = active();
    const index = visible.indexOf(selected);
    if (index >= 0 && page + step >= 1 && page + step <= pages(selected))
        return select(selected, playing, page + step);
    const next = visible[index < 0 ? 0 : (index + step + visible.length) % visible.length];
    select(next, playing, step < 0 ? pages(next) : 1);
}

$('#prev').onclick = () => move(-1);
$('#next').onclick = () => move(1);
$('#play').onclick = () => {
    playing = !playing;
    if (playing && !playable(selected)) return move(1);
    started = performance.now() - elapsed * 1000;
    render();
};
setInterval(() => {
    if (!playing) return;
    if (film(selected)) {
        elapsed = video.currentTime;
        if (video.ended) move(1);
        else clock();
        return;
    }
    elapsed = (performance.now() - started) / 1000;
    if (elapsed >= duration(selected)) move(1);
    else clock();
}, 150);

async function save(row, action, value, reverting = false) {
    if (saving || !row) return;
    saving = true;
    $('.cols').setAttribute('aria-busy', 'true');
    $('#seconds').readOnly = true;
    $('#undo').disabled = true;
    playing = false;
    const note = $('#note');
    note.textContent = 'Wird gespeichert …';
    note.classList.remove('error');
    const inverse = {move:'move', up:'down', down:'up', duration:'duration', toggle:'toggle'};
    const previous = {row, action:inverse[action],
        value:action === 'move' ? entries().indexOf(row) : duration(row)};
    const field = action === 'move' ? 'position' : 'seconds';
    try {
        const response = await fetch('/change/' + row.dataset.id, {
            method:'POST',
            body:new URLSearchParams({action, [field]:value, revision:rows.dataset.revision,
                token:$('[name=token]').value}),
            signal:AbortSignal.timeout(10000)
        });
        if (response.redirected || response.status === 403) {
            location.assign('/login');
            return;
        }
        if (!response.ok) throw new Error();
        rows.dataset.revision = (await response.json()).revision;
        if (action === 'toggle') row.querySelector('.toggle').ariaChecked = String(!enabled(row));
        if (action === 'duration') row.dataset.seconds = value;
        if (action === 'move') {
            const others = entries().filter(entry => entry !== row);
            rows.insertBefore(row, others[value] || null);
        }
        if (action === 'up') rows.insertBefore(row, row.previousElementSibling);
        if (action === 'down') rows.insertBefore(row.nextElementSibling, row);
        if (action === 'remove') {
            row.remove();
            undo.length = 0;
            location.reload();
            return;
        }
        if (reverting) undo.pop();
        else undo.push(previous);
        select(row);
        note.textContent = reverting ? 'Änderung zurückgenommen.' : 'Änderungen gespeichert.';
    } catch {
        render();
        note.classList.add('error');
        note.textContent = 'Speicherung nicht bestätigt. Bitte Seite neu laden und Stand prüfen.';
        note.scrollIntoView({block:'nearest'});
    } finally {
        saving = false;
        $('.cols').removeAttribute('aria-busy');
        $('#seconds').readOnly = false;
        $('#undo').disabled = !undo.length;
    }
}

$('.cols').addEventListener('click', event => {
    if (saving) event.stopPropagation();
}, true);
rows.onclick = event => {
    const button = event.target.closest('button');
    if (!button || saving) return;
    const row = button.closest('.entry');
    if (button.dataset.action) return save(row, button.dataset.action);
    if (button.matches('.toggle')) return save(row, 'toggle');
    select(row);
    if (button.matches('.duration')) {
        $('#seconds').focus();
        $('#seconds').select();
    } else if (matchMedia('(max-width:820px)').matches) {
        $('aside').scrollIntoView({block:'nearest'});
    }
};
$('#undo').onclick = () => {
    const last = undo.at(-1);
    if (last) save(last.row, last.action, last.value, true);
};
$('#seconds').onfocus = () => {
    playing = false;
    $('#play').textContent = '▶';
    $('#play').ariaLabel = 'Abspielen';
};
$('#seconds').onchange = event => {
    const input = event.target;
    if (!input.reportValidity()) {
        input.value = duration(selected);
        $('#note').textContent = 'Bitte eine ganze Zahl von 1 bis 3600 eingeben.';
    } else if (input.valueAsNumber !== duration(selected)) {
        save(selected, 'duration', input.valueAsNumber);
    }
};
$('#seconds').onkeydown = event => {
    if (event.key === 'Enter') event.target.blur();
};
$('#minus').onclick = () => save(selected, 'duration', duration(selected) - 1);
$('#plus').onclick = () => save(selected, 'duration', duration(selected) + 1);
$('#delete').onclick = () => {
    if (confirm('„' + $('#name').textContent + '“ aus der Liste entfernen? Die Datei bleibt in der Mediathek.'))
        save(selected, 'remove');
};
window.onpageshow = event => { if (event.persisted) location.reload(); };
render();

// Keep the original order until the server confirms the drop.
let drag = null;

function markDrop() {
    const {row, x, y, candidates, ghost} = drag;
    const rect = rows.getBoundingClientRect();
    const inside = x >= rect.left && x <= rect.right && y >= rect.top - 24 && y <= rect.bottom + 24;
    ghost.style.left = Math.max(4, Math.min(x + 14, innerWidth - ghost.offsetWidth - 4)) + 'px';
    ghost.style.top = Math.min(y + 12, innerHeight - ghost.offsetHeight - 4) + 'px';
    drag.marker?.classList.remove('before-drop','after-drop');
    drag.position = null;
    if (!inside) return;
    const index = candidates.findIndex(entry => {
        const box = entry.getBoundingClientRect();
        return y < box.top + box.height / 2;
    });
    const target = index < 0 ? candidates.length : index;
    if (target === entries().indexOf(row)) return;
    drag.position = target;
    drag.marker = candidates[target] || candidates.at(-1);
    drag.marker.classList.add(index < 0 ? 'after-drop' : 'before-drop');
}

function scrollDrag() {
    if (!drag?.ghost) return;
    const step = drag.y < 55 ? -10 : drag.y > innerHeight - 55 ? 10 : 0;
    if (step) {
        window.scrollBy(0, step);
        markDrop();
    }
    drag.frame = requestAnimationFrame(scrollDrag);
}

rows.addEventListener('pointerdown', event => {
    const pick = event.target.closest('.pick');
    if (!pick || !pick.querySelector('.grip') || !event.isPrimary || event.button !== 0 ||
        saving || drag || (event.pointerType !== 'mouse' && !event.target.closest('.grip'))) return;
    const row = pick.closest('.entry');
    drag = {row, pick, id:event.pointerId, start:event.clientY,
        candidates:entries().filter(entry => entry !== row)};
    pick.setPointerCapture(event.pointerId);
});

rows.addEventListener('pointermove', event => {
    if (drag?.id !== event.pointerId) return;
    drag.x = event.clientX;
    drag.y = event.clientY;
    if (!drag.ghost) {
        if (Math.abs(drag.start - drag.y) < 5) return;
        drag.ghost = document.createElement('div');
        drag.ghost.className = 'drag-label';
        drag.ghost.textContent = drag.row.querySelector('b').textContent;
        document.body.append(drag.ghost);
        drag.row.classList.add('lifting');
        scrollDrag();
    }
    markDrop();
});

function finishDrag(commit) {
    if (!drag) return;
    const {row, pick, id, ghost, marker, frame, position} = drag;
    drag = null;
    if (pick.hasPointerCapture(id)) pick.releasePointerCapture(id);
    if (!ghost) return;
    cancelAnimationFrame(frame);
    ghost.remove();
    row.classList.remove('lifting');
    marker?.classList.remove('before-drop','after-drop');
    if (commit && position != null) save(row, 'move', position);
}

rows.addEventListener('pointerup', event => {
    if (drag?.id === event.pointerId) finishDrag(true);
});
for (const name of ['lostpointercapture','pointercancel']) {
    rows.addEventListener(name, event => {
        if (drag?.id === event.pointerId) finishDrag(false);
    });
}
window.addEventListener('blur', () => finishDrag(false));
window.addEventListener('keydown', event => {
    if (event.key === 'Escape') finishDrag(false);
});

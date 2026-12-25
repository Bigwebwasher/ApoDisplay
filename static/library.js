'use strict';
const $ = selector => document.querySelector(selector);
const dialog = $('dialog');
const video = $('video');
let item, page;

function filter() {
    const term = $('input[type=search]').value.trim().toLowerCase();
    const type = $('select').value;
    for (const card of document.querySelectorAll('article')) {
        card.hidden = (type && card.dataset.kind !== type) ||
            !card.querySelector('h2').textContent.toLowerCase().includes(term);
    }
    $('#empty').hidden = !!$('article:not([hidden])');
}
$('input[type=search]').oninput = filter;
$('select').onchange = filter;

function showPage(n) {
    page = n;
    const count = Number(item.dataset.pages);
    $('dialog img').src = '/image/' + item.dataset.id + (n > 1 ? '-' + n : '');
    $('.pages span').textContent = n + ' / ' + count;
    $('#back').disabled = n === 1;
    $('#forward').disabled = n === count;
}
$('#back').onclick = () => showPage(page - 1);
$('#forward').onclick = () => showPage(page + 1);
$('#close').onclick = () => dialog.close();
dialog.onclose = () => {
    video.pause();
    video.removeAttribute('src');
    video.load();
};
$('.library').onclick = event => {
    const card = event.target.closest('article');
    if (!card) return;
    const title = card.querySelector('h2').textContent;
    if (event.target.closest('.danger')) {
        const warning = card.querySelector('form a') ?
            ' Das Medium wird auch aus der Wiedergabeliste entfernt.' : '';
        if (!confirm('„' + title + '“ endgültig von der Festplatte löschen?' + warning +
                     ' Vorhandene Sicherungen bleiben erhalten.')) {
            event.preventDefault();
        } else if (warning) {
            const field = document.createElement('input');
            field.type = 'hidden';
            field.name = 'listed';
            field.value = 'yes';
            card.querySelector('form').append(field);
        }
        return;
    }
    if (!event.target.closest('.preview')) return;
    item = card;
    $('#title').textContent = title;
    const film = card.dataset.kind === 'video';
    video.hidden = !film;
    $('dialog img').hidden = film;
    $('.pages').hidden = Number(card.dataset.pages) < 2;
    if (film) video.src = '/video/' + card.dataset.id;
    else showPage(1);
    dialog.showModal();
};
$('[type=file]').onchange = event => {
    $('output').textContent = event.target.files[0]?.name || 'Keine Datei ausgewählt';
};
const drop = $('#upload');
drop.onsubmit = event => {
    const limit = drop.dataset.limit;
    if ($('[type=file]').files[0].size > limit * 1024 ** 2) {
        event.preventDefault();
        alert('Bitte eine Datei bis ' + limit + ' MiB wählen.');
        return;
    }
    $('#upload button').disabled = true;
    $('#upload span').hidden = false;
};
window.onpageshow = event => { if (event.persisted) location.reload(); };

for (const type of ['dragover','drop']) {
    document.addEventListener(type, event => {
        if (event.dataTransfer.types.includes('Files')) event.preventDefault();
    });
}
drop.ondragover = event => {
    event.preventDefault();
    drop.classList.add('drag');
};
drop.ondragleave = event => {
    if (!drop.contains(event.relatedTarget)) drop.classList.remove('drag');
};
drop.ondrop = event => {
    event.preventDefault();
    drop.classList.remove('drag');
    if ($('#upload button').disabled) return;
    if (event.dataTransfer.files.length !== 1) return alert('Bitte jeweils eine Datei ablegen.');
    const input = $('[type=file]');
    input.files = event.dataTransfer.files;
    input.dispatchEvent(new Event('change'));
    drop.requestSubmit();
};

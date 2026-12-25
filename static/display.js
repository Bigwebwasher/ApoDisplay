'use strict';

const stage = document.querySelector('#stage');
const logo = document.querySelector('#brand');
const failed = new Map();
const stopped = () => config.paused || config.black;
const player = () => stage.lastElementChild?.matches('video') ? stage.lastElementChild : null;
let lastOffer, expiresAt;
let retryOfferAt = 0;
let config, current = '', loading = false, elapsed = 0, last = performance.now();
let offline = false, prepared, lastFrame = 0, stall = 0, generation = 0;

function release(el) {
    if (el?.matches('video')) {
        el.pause();
        el.removeAttribute('src');
        el.load();
    }
    el?.remove();
}

function clearStage() {
    for (const el of [...stage.children]) release(el);
    const empty = document.createElement('span');
    empty.textContent = 'ApoDisplay';
    stage.append(empty);
    current = '';
    generation++;
}

function apply(next) {
    if (config && next.reload !== config.reload) return location.reload();
    const before = config && stopped();
    config = next;
    expiresAt = config.items.find(x => x.offers)?.expires * 1000;
    document.body.classList.toggle('black', config.black);
    logo.hidden = !config.visible;
    if (config.visible) {
        const path = '/logo/' + config.logo;
        if (logo.getAttribute('src') !== path) logo.src = path;
        logo.style.width = config.size + '%';
        logo.style.inset = config.corner[0] === 't' ? '3% auto auto' : 'auto auto 3%';
        logo.style[config.corner[1] === 'l' ? 'left' : 'right'] = '3%';
    } else logo.removeAttribute('src');
    if (current && !config.items.some(x => x.id === current &&
        (!x.offers || (x.offers.includes(lastOffer) && stage.lastElementChild.dataset.rev === x.rev)))) clearStage();
    if (stopped()) player()?.pause();
    else if (before && player() && !player().ended) player().play().catch(() => {});
    if (prepared && !config.items.some(x => x.id === prepared.id)) {
        release(prepared.el);
        prepared = null;
    }
}

async function refresh() {
    try {
        const mode = config?.black ? 'black' : config?.paused ? 'pause' :
            failed.size ? 'error' : 'play';
        const progress = Math.floor(player()?.currentTime ?? elapsed / 1000);
        const headers = {'X-ApoDisplay':'player','X-Display-Version':config?.version || ''};
        const response = await fetch('/state?' + new URLSearchParams({current,mode,progress}),
            {headers, signal:AbortSignal.timeout(4000)});
        if (!response.ok) throw Error();
        if (response.status !== 204) apply(await response.json());
        if (offline) failed.clear();
        offline = false;
        if (config.visible && logo.complete && !logo.naturalWidth) logo.src = '/logo/' + config.logo;
    } catch {
        offline = true;
    }
    window.webkit?.messageHandlers?.heartbeat?.postMessage(1);
    setTimeout(refresh,1000);
}

// Keep only the next element warm. Videos start playing at the transition.
function prepare(item) {
    if (item.offers || prepared?.id === item.id) return;
    release(prepared?.el);
    const el = document.createElement(item.video ? 'video' : 'img');
    el.muted = true;
    el.playsInline = true;
    el.preload = 'auto';
    el.src = (item.video ? '/video/' : '/image/') + item.id;
    prepared = {id:item.id, el};
    if (!item.video) el.decode().catch(() => {});
}

function offerFrame(item) {
    const choices = item.offers.filter(sku => sku !== lastOffer);
    const sku = choices[Math.floor(Math.random()*choices.length)] || item.offers[0];
    const el = document.createElement('iframe');
    el.tabIndex = -1;
    el.dataset.rev = item.rev;
    el.dataset.sku = sku;
    el.style.opacity = '0';
    const ready = new Promise((resolve,reject) => {
        el.onload = async () => {
            try {
                const photo = el.contentDocument?.querySelector(".product");
                if (!photo) return reject("unavailable");
                await photo.decode();
                resolve();
            } catch { reject(); }
        };
        el.onerror = reject;
        el.src = '/display/offer/' + sku;
        stage.append(el);
    });
    return {el,ready};
}

async function show(next) {
    const token = generation;
    const previous = stage.lastElementChild;
    if (next.offers) {
        release(prepared?.el);
        prepared = offerFrame(next);
    } else prepare(next);
    const {el,ready} = prepared;
    prepared = null;
    loading = true;
    let timer;
    try {
        await Promise.race([ready || (next.video ? el.play() : el.decode()),
            new Promise((_,reject) => {timer = setTimeout(reject,8000);})]);
        if (generation !== token || !config.items.some(x => x.id === next.id && x.rev === next.rev) || (current && stopped())) {
            release(el);
            return;
        }
        if (stopped()) el.pause?.();
        previous?.pause?.();
        if (next.offers) {
            lastOffer = el.dataset.sku;
            el.style.opacity = '';
        } else stage.append(el);
        if (previous && config.effect !== 'none') {
            const frames = config.effect === 'fade' ? [{opacity:0},{opacity:1}] :
                [{transform:'translateX(100%)'},{transform:'translateX(0)'}];
            el.animate(frames,{duration:450,easing:'ease-in-out'}).finished
                .then(() => release(previous), () => release(previous));
        } else release(previous);
        current = next.id;
        elapsed = lastFrame = stall = 0;
    } catch (error) {
        release(el);
        if (error === "unavailable") retryOfferAt = performance.now() + 1200;
        else failed.set(next.id, performance.now()+3000);
    } finally {
        clearTimeout(timer);
        loading = false;
    }
}

function tick() {
    const now = performance.now();
    const delta = now - last;
    last = now;
    if (!config) return;
    // A cached slide must expire even if the local service is temporarily down.
    if (expiresAt && Date.now() >= expiresAt) {
        apply({...config, version:'', items:config.items.filter(x => !x.offers)});
    }
    if (loading || (stopped() && current)) return;
    elapsed += delta;
    for (const [id, until] of failed) if (now >= until) failed.delete(id);
    const items = failed.size || now < retryOfferAt
        ? config.items.filter(x => !failed.has(x.id) && (!x.offers || now >= retryOfferAt)) : config.items;
    if (!items.length) return;
    const i = items.findIndex(x => x.id === current);
    const next = items[(i+1)%items.length];
    if (i >= 0) {
        const movie = player();
        if (items.length > 1) prepare(next);
        if (movie) {
            stall = movie.currentTime === lastFrame ? stall + delta : 0;
            lastFrame = movie.currentTime;
            if (movie.error || stall > 6000) {
                failed.set(current, now+3000);
                clearStage();
                return;
            }
            if (!movie.ended) return;
            if (items.length === 1) {
                movie.currentTime = 0;
                movie.play().catch(() => {});
                return;
            }
        } else if ((items.length === 1 && !(next.offers?.length > 1)) || elapsed < items[i].seconds * 1000) return;
    }
    show(next);
}

refresh();
setInterval(tick,100);

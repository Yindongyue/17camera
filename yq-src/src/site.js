(function () {
  var head = document.querySelector('.site-head');
  if (head) {
    var onScroll = function () {
      head.classList.toggle('is-solid', window.scrollY > 80);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  // 入场动效
  var reveals = document.querySelectorAll('[data-reveal]');
  if (reveals.length && 'IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('in');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -8% 0px' });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('in'); });
  }

  // 阅读进度
  var line = document.querySelector('.progress-line');
  if (line) {
    var update = function () {
      var h = document.documentElement.scrollHeight - window.innerHeight;
      var p = h > 0 ? Math.min(1, window.scrollY / h) : 0;
      line.style.width = (p * 100).toFixed(2) + '%';
    };
    update();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
  }

  // 字号调节
  var sizes = { s: 'fs-s', m: 'fs-m', l: 'fs-l' };
  var buttons = document.querySelectorAll('[data-fs]');
  if (buttons.length) {
    var apply = function (key) {
      Object.keys(sizes).forEach(function (k) {
        document.body.classList.toggle(sizes[k], k === key);
      });
      buttons.forEach(function (b) {
        b.classList.toggle('is-on', b.getAttribute('data-fs') === key);
      });
      try { localStorage.setItem('yiqi-fs', key); } catch (e) {}
    };
    var saved = 'm';
    try { saved = localStorage.getItem('yiqi-fs') || 'm'; } catch (e) {}
    apply(saved);
    buttons.forEach(function (b) {
      b.addEventListener('click', function () {
        apply(b.getAttribute('data-fs'));
      });
    });
  }
  // 灯箱（相册页与放映机共用）
  var lb = document.getElementById('lightbox');
  var lbImg = document.getElementById('lbImg');
  var lbCap = document.getElementById('lbCaption');
  var lbList = [];
  var lbIndex = 0;
  function lbShow(i) {
    if (!lb || !lbList.length) return;
    lbIndex = ((i % lbList.length) + lbList.length) % lbList.length;
    var t = lbList[lbIndex];
    lbImg.src = t.getAttribute('data-full');
    lbImg.alt = t.getAttribute('data-caption') || '';
    lbCap.textContent = lbImg.alt;
    lb.hidden = false;
    document.body.style.overflow = 'hidden';
  }
  function lbHide() {
    if (!lb) return;
    lb.hidden = true;
    document.body.style.overflow = '';
  }
  if (lb) {
    document.getElementById('lbClose').addEventListener('click', lbHide);
    document.getElementById('lbPrev').addEventListener('click', function () { lbShow(lbIndex - 1); });
    document.getElementById('lbNext').addEventListener('click', function () { lbShow(lbIndex + 1); });
    lb.addEventListener('click', function (e) { if (e.target === lb) lbHide(); });
    document.addEventListener('keydown', function (e) {
      if (lb.hidden) return;
      if (e.key === 'Escape') lbHide();
      else if (e.key === 'ArrowLeft') lbShow(lbIndex - 1);
      else if (e.key === 'ArrowRight') lbShow(lbIndex + 1);
    });
  }

  // 相册内页：点击照片放大
  var gallery = document.querySelector('[data-gallery]');
  if (gallery) {
    var shots = Array.prototype.slice.call(gallery.querySelectorAll('[data-full]'));
    shots.forEach(function (t, i) {
      t.addEventListener('click', function (e) {
        e.preventDefault();
        lbList = shots;
        lbShow(i);
      });
    });
  }

  // 首页：老式幻灯片放映机
  var pj = document.querySelector('[data-projector]');
  if (pj) {
    var slides = Array.prototype.slice.call(pj.querySelectorAll('.pj-slide'));
    var pjThumbs = Array.prototype.slice.call(pj.querySelectorAll('.pj-thumb'));
    var track = pj.querySelector('.pj-track');
    var strip = pj.querySelector('.pj-tray-strip');
    var nowEl = pj.querySelector('[data-pj-now]');
    var totalEl = pj.querySelector('[data-pj-total]');
    var capEl = pj.querySelector('[data-pj-caption]');
    var playBtn = pj.querySelector('[data-pj="play"]');
    var viewport = pj.querySelector('.pj-viewport');
    var cur = 0;
    var timer = null;
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };

    function render() {
      track.style.transform = 'translateX(' + (-cur * 100) + '%)';
      nowEl.textContent = pad(cur + 1);
      totalEl.textContent = pad(slides.length);
      capEl.textContent = slides[cur].getAttribute('data-caption') || '';
      pjThumbs.forEach(function (t, i) { t.classList.toggle('is-on', i === cur); });
      var on = pjThumbs[cur];
      if (on && strip) {
        var left = on.offsetLeft - strip.clientWidth / 2 + on.offsetWidth / 2;
        if (strip.scrollTo) strip.scrollTo({ left: left, behavior: 'smooth' });
        else strip.scrollLeft = left;
      }
    }
    function go(step) {
      cur = (cur + step + slides.length) % slides.length;
      render();
    }
    function stopAuto() {
      if (timer) { clearInterval(timer); timer = null; }
      playBtn.classList.remove('is-on');
      playBtn.textContent = '▶';
    }
    function startAuto() {
      if (timer) return;
      timer = setInterval(function () { go(1); }, 4200);
      playBtn.classList.add('is-on');
      playBtn.textContent = '❚❚';
    }

    pj.querySelector('[data-pj="prev"]').addEventListener('click', function () { go(-1); });
    pj.querySelector('[data-pj="next"]').addEventListener('click', function () { go(1); });
    playBtn.addEventListener('click', function () { if (timer) stopAuto(); else startAuto(); });
    pj.querySelector('[data-pj="zoom"]').addEventListener('click', function () {
      stopAuto();
      lbList = slides;
      lbShow(cur);
    });
    viewport.addEventListener('click', function () {
      stopAuto();
      lbList = slides;
      lbShow(cur);
    });
    pjThumbs.forEach(function (t, i) {
      t.addEventListener('click', function () { cur = i; render(); });
    });
    document.addEventListener('keydown', function (e) {
      if (lb && !lb.hidden) return;
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      var r = pj.getBoundingClientRect();
      if (r.top > window.innerHeight * 0.62 || r.bottom < window.innerHeight * 0.38) return;
      e.preventDefault();
      go(e.key === 'ArrowLeft' ? -1 : 1);
    });
    render();
  }
})();

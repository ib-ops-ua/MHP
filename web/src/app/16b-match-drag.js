  // ---------------------------------------------------------------- «Знайди відповідність»: real dragging
  //
  // Owner request (R2 feedback): the exercise is called «перетягни», so a card must actually move.
  // Press a card in either column and drag it: a ghost copy follows the finger, a rope connects it
  // to where it started, and the card under the finger in the other column lights up. Releasing on
  // it checks the pair (same rules as tapping). A short press without movement stays a tap.

  let mDrag = null,
    mDragEndedAt = -Infinity; // not 0: taps in the first 350 ms after the page loads were swallowed
  function matchDragJustEnded() {
    return performance.now() - mDragEndedAt < 350;
  }
  function mdCard(el) {
    return el?.closest?.('[data-matchleft],[data-matchright]') || null;
  }
  function mdCleanup() {
    if (!mDrag) return;
    mDrag.ghost?.remove();
    mDrag.rope?.remove();
    mDrag.src.classList.remove('md-source');
    document.querySelectorAll('.md-target').forEach(x => x.classList.remove('md-target'));
    document.documentElement.classList.remove('md-active');
    mDrag = null;
  }
  function mdTargetAt(x, y) {
    if (!mDrag) return null;
    mDrag.ghost.style.visibility = 'hidden';
    const hit = mdCard(document.elementFromPoint(x, y));
    mDrag.ghost.style.visibility = '';
    if (!hit || hit.disabled) return null;
    const wanted = mDrag.side === 'left' ? 'matchright' : 'matchleft';
    return hit.dataset[wanted] !== undefined ? hit : null;
  }
  document.addEventListener(
    'pointerdown',
    ev => {
      if (S.session?.type !== 'matching' || S.screen !== 'play' || ev.button > 0) return;
      const src = mdCard(ev.target);
      if (!src || src.disabled) return;
      const r = src.getBoundingClientRect();
      mDrag = {
        src,
        side: src.dataset.matchleft !== undefined ? 'left' : 'right',
        id: +(src.dataset.matchleft ?? src.dataset.matchright),
        x0: ev.clientX,
        y0: ev.clientY,
        cx: r.left + r.width / 2,
        cy: r.top + r.height / 2,
        dx: ev.clientX - r.left,
        dy: ev.clientY - r.top,
        w: r.width,
        moved: false,
        pointer: ev.pointerId,
      };
    },
    true,
  );
  document.addEventListener(
    'pointermove',
    ev => {
      if (!mDrag || ev.pointerId !== mDrag.pointer) return;
      if (!mDrag.moved) {
        if (Math.hypot(ev.clientX - mDrag.x0, ev.clientY - mDrag.y0) < 8) return;
        mDrag.moved = true;
        const g = mDrag.src.cloneNode(true);
        g.removeAttribute('data-matchleft');
        g.removeAttribute('data-matchright');
        g.className = mDrag.src.className + ' md-ghost';
        g.style.width = mDrag.w + 'px';
        g.setAttribute('aria-hidden', 'true');
        document.body.appendChild(g);
        const rope = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        rope.setAttribute('class', 'md-rope');
        rope.innerHTML = '<line/><circle r="6"/>';
        document.body.appendChild(rope);
        mDrag.ghost = g;
        mDrag.rope = rope;
        mDrag.src.classList.add('md-source');
        document.documentElement.classList.add('md-active');
      }
      ev.preventDefault();
      mDrag.ghost.style.transform = `translate(${ev.clientX - mDrag.dx}px, ${ev.clientY - mDrag.dy}px) rotate(-2deg)`;
      const line = mDrag.rope.firstChild,
        dot = mDrag.rope.lastChild;
      line.setAttribute('x1', mDrag.cx);
      line.setAttribute('y1', mDrag.cy);
      line.setAttribute('x2', ev.clientX);
      line.setAttribute('y2', ev.clientY);
      dot.setAttribute('cx', mDrag.cx);
      dot.setAttribute('cy', mDrag.cy);
      const tgt = mdTargetAt(ev.clientX, ev.clientY);
      document.querySelectorAll('.md-target').forEach(x => x !== tgt && x.classList.remove('md-target'));
      tgt?.classList.add('md-target');
    },
    { capture: true, passive: false },
  );
  function mdEnd(ev, cancelled) {
    if (!mDrag || ev.pointerId !== mDrag.pointer) return;
    const d = mDrag,
      tgt = !cancelled && d.moved ? mdTargetAt(ev.clientX, ev.clientY) : null;
    if (d.moved) mDragEndedAt = performance.now();
    mdCleanup();
    if (!tgt || S.session?.type !== 'matching') return;
    const a = S.session;
    if (d.side === 'left') {
      a.selected = d.id;
      matchPick('right', +tgt.dataset.matchright);
    } else {
      a.selected = +tgt.dataset.matchleft;
      matchPick('right', d.id);
    }
  }
  document.addEventListener('pointerup', ev => mdEnd(ev, false), true);
  document.addEventListener('pointercancel', ev => mdEnd(ev, true), true);

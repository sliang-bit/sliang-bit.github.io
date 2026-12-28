// A toy memory map for this page: textbook placement rules on 128 units, written from scratch.
(function () {
  const UNITS = 128;
  const KIND = { 2: 'small', 5: 'medium', 12: 'large' };
  const NAME = { 2: t('Small'), 5: t('Medium'), 12: t('Large') };

  // The memory is a list of neighboring blocks. state: 'used', 'free', or 'lost' (given back but never reused).
  function createMemory(rule, merge) {
    let blocks = [{ size: UNITS, state: 'free' }];
    const memory = {
      rule, merge, refused: 0, met: 0,
      get blocks() { return blocks; },
      ask(size) {
        const gaps = blocks.filter(b => b.state === 'free' && b.size >= size);
        const tightest = gaps.reduce((a, b) => (b.size < a.size ? b : a), gaps[0]);
        const gap = rule === 'best' ? tightest : gaps[0];
        if (!gap) { memory.refused += 1; return null; }
        const block = { size, state: 'used' };
        const rest = gap.size - size;
        blocks.splice(blocks.indexOf(gap), 1, block, ...(rest ? [{ size: rest, state: 'free' }] : []));
        memory.met += 1;
        return block;
      },
      giveBack(block) {
        block.state = rule === 'never' ? 'lost' : 'free';
        memory.join();
      },
      join() {
        if (!memory.merge) return;
        blocks = blocks.reduce((list, b) => {
          const last = list[list.length - 1];
          if (last && last.state === 'free' && b.state === 'free') list[list.length - 1] = { size: last.size + b.size, state: 'free' };
          else list.push(b);
          return list;
        }, []);
      },
    };
    return memory;
  }

  // The sample program: a fixed list of steps. { ask: size } or { back: number of an earlier request }.
  const program = (() => {
    let seed = 31;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const steps = [], live = [];
    let asked = 0;
    for (let i = 0; i < 90; i++) {
      if (live.length > 17 && random() < 0.5) {
        steps.push({ back: live.splice(Math.floor(random() * live.length), 1)[0] });
      } else {
        const r = random();
        steps.push({ ask: r < 0.4 ? 2 : r < 0.75 ? 5 : 12 });
        live.push(asked++);
      }
    }
    return steps;
  })();

  function runStep(memory, step, given) {
    if (step.ask) {
      const block = memory.ask(step.ask);
      given.push(block);
      return block;
    }
    if (given[step.back]) memory.giveBack(given[step.back]);
    return given[step.back];
  }

  // ---- The map ----
  const heap = document.getElementById('heap');
  const say = document.getElementById('say');
  const mergeBox = document.getElementById('merge');
  const playButton = document.getElementById('play');
  const narrow = matchMedia('(max-width: 700px)');
  let memory = createMemory('first', true);
  let timer = null;

  const total = (state) => memory.blocks.filter(b => b.state === state).reduce((sum, b) => sum + b.size, 0);
  const largestGap = () => Math.max(0, ...memory.blocks.filter(b => b.state === 'free').map(b => b.size));

  function draw() {
    const columns = narrow.matches ? 16 : 32;
    heap.style.gridTemplateColumns = `repeat(${columns}, minmax(0, 1fr))`;
    heap.replaceChildren();
    let at = 0;
    for (const block of memory.blocks) {
      const parts = [];
      // A block that runs past the end of a row continues on the next one.
      for (let left = block.size; left > 0;) {
        const width = Math.min(left, columns - (at % columns));
        const part = document.createElement(block.state === 'used' ? 'button' : 'div');
        part.style.gridColumn = `span ${width}`;
        part.className = block.state === 'used' ? KIND[block.size] : block.state;
        parts.push(part);
        at += width;
        left -= width;
      }
      parts[0].classList.add('start');
      parts[parts.length - 1].classList.add('end');
      if (block.state === 'used') {
        parts.forEach((part, i) => {
          part.type = 'button';
          part.setAttribute('aria-label', t('{0} block of {1} units. Give it back', NAME[block.size], block.size));
          if (i) { part.tabIndex = -1; part.setAttribute('aria-hidden', 'true'); }
          part.addEventListener('click', () => giveBack(block));
          part.addEventListener('mouseenter', () => parts.forEach(p => p.classList.add('hot')));
          part.addEventListener('mouseleave', () => parts.forEach(p => p.classList.remove('hot')));
        });
      }
      heap.append(...parts);
    }
    document.getElementById('f-used').textContent = total('used');
    document.getElementById('f-free').textContent = total('free');
    document.getElementById('f-gap').textContent = largestGap();
    document.getElementById('f-no').textContent = memory.refused;
  }

  function refusal(size) {
    const free = total('free');
    if (free >= size) return t('Refused: {0} units are free, but the largest gap is {1}. The free space is in pieces too small to use.', free, largestGap());
    if (memory.rule === 'never') return t('Refused: the memory has run out, because blocks that were given back are never reused.');
    return t('Refused: only {0} units are free. Give something back first.', free);
  }

  function ask(size) {
    stop();
    say.textContent = memory.ask(size) ? t('Placed a block of {0} units.', size) : refusal(size);
    draw();
  }

  function giveBack(block) {
    stop();
    memory.giveBack(block);
    say.textContent = memory.rule === 'never'
      ? t('{0} units given back, but this rule never uses them again.', block.size)
      : t('{0} units given back. The largest gap is now {1}.', block.size, largestGap());
    draw();
    heap.focus({ preventScroll: true });
  }

  function stop() {
    clearInterval(timer);
    timer = null;
    playButton.textContent = t('Run a sample program');
  }

  function empty() {
    stop();
    memory = createMemory(memory.rule, mergeBox.checked);
    say.textContent = t('The memory is empty.');
    draw();
  }

  function play() {
    if (timer) { stop(); return; }
    memory = createMemory(memory.rule, mergeBox.checked);
    const given = [];
    let i = 0;
    say.textContent = t('Running…');
    playButton.textContent = t('Stop');
    timer = setInterval(() => {
      const step = program[i++];
      runStep(memory, step, given);
      if (i === program.length) {
        stop();
        say.textContent = t('Finished: {0} requests met, {1} refused.', memory.met, memory.refused);
      }
      draw();
    }, 160);
  }

  document.querySelectorAll('[data-ask]').forEach(b => b.addEventListener('click', () => ask(Number(b.dataset.ask))));
  const rules = document.querySelectorAll('[data-rule]');
  rules.forEach(b => b.addEventListener('click', () => {
    rules.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    memory.rule = b.dataset.rule;
    mergeBox.disabled = b.dataset.rule === 'never';
    empty();
  }));
  mergeBox.addEventListener('change', () => {
    memory.merge = mergeBox.checked;
    memory.join();
    draw();
  });
  playButton.addEventListener('click', play);
  document.getElementById('reset').addEventListener('click', empty);
  narrow.addEventListener('change', draw);

  // Start partway through the program, so there is something to click.
  const opening = [];
  program.slice(0, 45).forEach(step => runStep(memory, step, opening));
  memory.refused = 0;
  say.textContent = t('Some blocks are already here. Click one to give it back, or ask for more.');
  draw();

  // ---- The same program under each rule ----
  const setups = [
    [t('Tightest gap'), 'best', true],
    [t('First gap that fits'), 'first', true],
    [t('First gap that fits, without merging'), 'first', false],
    [t('Never reuse'), 'never', true],
  ];
  const table = document.querySelector('#compare tbody');
  for (const [name, rule, merge] of setups) {
    const trial = createMemory(rule, merge), given = [];
    program.forEach(step => runStep(trial, step, given));
    const row = table.insertRow();
    [name, trial.met, trial.refused].forEach(value => row.insertCell().append(value));
  }

  // ---- What tuning gained: [name, value, is it the final version] ----
  function addBars(id, full, unit, entries) {
    const box = document.getElementById(id);
    for (const [name, value, final] of entries) {
      const label = document.createElement('div'), row = document.createElement('div'), track = document.createElement('div');
      const bar = document.createElement('span'), number = document.createElement('b');
      label.className = 'name';
      label.textContent = name;
      row.className = 'row';
      track.className = 'track';
      bar.className = `bar ${final ? 'mine' : 'base'}`;
      bar.style.width = `${100 * value / full}%`;
      number.textContent = value.toFixed(1) + unit;
      track.append(bar);
      row.append(track, number);
      box.append(label, row);
    }
  }
  addBars('space', 100, '%', [
    [t('Least compact variant'), 61.9, false],
    [t('Final version'), 68.5, true],
  ]);
  addBars('time', 20, '', [
    [t('Slowest variant'), 7.7, false],
    [t("Course's reference speed"), 10.7, false],
    [t('Final version'), 15.3, true],
  ]);

  // ---- Results: average memory use per group of four tests, in percent ----
  const results = [
    [t('Mixed programs'), t('Generated strings, arrays and records'), 87.8, 22.2],
    [t('Logic solver'), t('Decision diagrams'), 71.0, 36.0],
    [t('Puzzle checker'), t("Checks another assignment's answers"), 62.3, 15.5],
    [t('Word counting'), t('Phrases counted in classic books'), 52.8, 9.9],
  ];
  const bars = document.getElementById('bars');
  for (const [name, detail, mine, base] of results) {
    const label = document.createElement('div');
    label.className = 'name';
    label.append(name);
    const small = document.createElement('span');
    small.textContent = detail;
    label.append(small);
    const pair = document.createElement('div');
    for (const [kind, who, value] of [['mine', t('My allocator'), mine], ['base', t('Never reuses memory'), base]]) {
      const row = document.createElement('div'), track = document.createElement('div');
      const bar = document.createElement('span'), number = document.createElement('b');
      row.className = 'row';
      row.title = `${who}: ${value.toFixed(1)}%`;
      track.className = 'track';
      bar.className = `bar ${kind}`;
      bar.style.width = `${value}%`;
      number.textContent = `${Math.round(value)}%`;
      track.append(bar);
      row.append(track, number);
      pair.append(row);
    }
    bars.append(label, pair);
  }
})();

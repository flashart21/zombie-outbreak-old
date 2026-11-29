// All the sounds are made on the fly with the Web Audio API: no audio files.

const Sound = {
  ctx: null,
  muted: false,

  start() {
    if (!this.ctx) this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (this.ctx.state === "suspended") this.ctx.resume();
  },

  // A short tone that can slide from one pitch to another.
  tone(freq, duration, type = "sine", volume = 0.2, slideTo = null, delay = 0) {
    if (this.muted || !this.ctx) return;
    const t = this.ctx.currentTime + delay;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, t);
    if (slideTo) osc.frequency.exponentialRampToValueAtTime(slideTo, t + duration);
    gain.gain.setValueAtTime(volume, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + duration);
    osc.connect(gain).connect(this.ctx.destination);
    osc.start(t);
    osc.stop(t + duration);
  },

  // A burst of filtered noise: hits, cracks, radio static.
  noise(duration, freq, volume = 0.2, filter = "lowpass", delay = 0) {
    if (this.muted || !this.ctx) return;
    const t = this.ctx.currentTime + delay;
    const buffer = this.ctx.createBuffer(1, this.ctx.sampleRate * duration, this.ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    const src = this.ctx.createBufferSource();
    const f = this.ctx.createBiquadFilter();
    const gain = this.ctx.createGain();
    src.buffer = buffer;
    f.type = filter;
    f.frequency.value = freq;
    gain.gain.setValueAtTime(volume, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + duration);
    src.connect(f).connect(gain).connect(this.ctx.destination);
    src.start(t);
  },

  growl() { this.tone(110, 0.7, "sawtooth", 0.18, 42); this.noise(0.6, 350, 0.25); },
  bite() { this.noise(0.12, 1200, 0.25, "bandpass"); this.tone(220, 0.15, "square", 0.05, 120); },
  hammer() { this.noise(0.07, 900, 0.5, "lowpass"); this.noise(0.07, 900, 0.4, "lowpass", 0.16); },
  thud() { this.tone(70, 0.15, "sine", 0.35, 40); this.noise(0.08, 300, 0.2); },
  crack() { this.noise(0.35, 2500, 0.4, "highpass"); this.tone(180, 0.3, "square", 0.08, 50); },
  radio() { this.noise(0.4, 1800, 0.12, "bandpass"); this.tone(1200, 0.05, "square", 0.03, null, 0.42); },
  plank() { this.tone(520, 0.12, "triangle", 0.15); this.tone(780, 0.18, "triangle", 0.12, null, 0.1); },
  cure() {
    // A rising chime: three triangle tones climbing to signal a successful cure.
    this.tone(523, 0.18, "triangle", 0.14);
    this.tone(784, 0.22, "triangle", 0.12, null, 0.14);
    this.tone(1047, 0.30, "triangle", 0.10, null, 0.28);
  },
  heartbeat(volume) { this.tone(58, 0.14, "sine", volume, 40); this.tone(52, 0.16, "sine", volume * 0.8, 38, 0.2); },
  // A human scream: a wobbly voice-like tone that rises then falls, plus breath.
  scream(delay = 0, volume = 0.09) {
    if (this.muted || !this.ctx) return;
    const t = this.ctx.currentTime + delay;
    const base = 650 + Math.random() * 350;
    const osc = this.ctx.createOscillator(), vib = this.ctx.createOscillator();
    const vibDepth = this.ctx.createGain(), formant = this.ctx.createBiquadFilter(), gain = this.ctx.createGain();
    osc.type = "sawtooth";
    osc.frequency.setValueAtTime(base, t);
    osc.frequency.linearRampToValueAtTime(base * 1.6, t + 0.25);
    osc.frequency.exponentialRampToValueAtTime(base * 0.6, t + 1.1);
    vib.frequency.value = 6 + Math.random() * 3;
    vibDepth.gain.value = 35;
    vib.connect(vibDepth).connect(osc.frequency);
    formant.type = "bandpass";
    formant.frequency.value = 1300;
    formant.Q.value = 3;
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + 0.08);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 1.15);
    osc.connect(formant).connect(gain).connect(this.ctx.destination);
    osc.start(t); vib.start(t);
    osc.stop(t + 1.2); vib.stop(t + 1.2);
    this.noise(0.9, 2200, volume * 0.6, "bandpass", delay);
  },
  // Thunder: a sharp crack then a long low rumble.
  thunder() { this.noise(0.25, 3000, 0.35, "highpass"); this.noise(2.8, 160, 0.5, "lowpass", 0.15); },
  // A crowd murmur for the "crowded" event.
  crowd() { for (let i = 0; i < 5; i++) this.tone(180 + Math.random() * 120, 0.5, "sawtooth", 0.025, null, i * 0.12); },
  win() { [392, 494, 587, 784].forEach((f, i) => this.tone(f, 0.8, "triangle", 0.12, null, i * 0.18)); },
  lose() { [220, 196, 165, 110].forEach((f, i) => this.tone(f, 1.0, "sawtooth", 0.08, null, i * 0.3)); this.growl(); },
};

// Background music, also made live: a dark drone, a music-box melody in a minor
// key with an echo, and whispers. It speeds up when more of the campus is lost.
const Music = {
  on: true,
  started: false,
  tension: 0,
  step: 0,
  nextTime: 0,
  // A minor with a raised 7th (G#): the classic "creepy music box" sound.
  melody: [69, 72, 76, 81, 80, 76, 72, 71, 69, 72, 75, 76, 74, 71, 68, 69,
           64, 69, 72, 71, 68, 71, 74, 72, 69, 65, 64, 68, 71, 69, null, null],

  start() {
    const ctx = Sound.ctx;
    if (this.started || !ctx) return;
    this.started = true;
    this.out = ctx.createGain();
    this.out.gain.value = this.on && !Sound.muted ? 0.5 : 0;
    this.out.connect(ctx.destination);

    // Drone: two detuned low saws through a slowly breathing low-pass filter.
    this.filter = ctx.createBiquadFilter();
    this.filter.type = "lowpass";
    this.filter.frequency.value = 180;
    const droneGain = ctx.createGain();
    droneGain.gain.value = 0.11;
    for (const f of [55, 55.6, 82.4]) {
      const o = ctx.createOscillator();
      o.type = "sawtooth";
      o.frequency.value = f;
      o.connect(this.filter);
      o.start();
    }
    const lfo = ctx.createOscillator(), depth = ctx.createGain();
    lfo.frequency.value = 0.08;
    depth.gain.value = 90;
    lfo.connect(depth).connect(this.filter.frequency);
    lfo.start();
    this.filter.connect(droneGain).connect(this.out);

    // Echo for the music box.
    this.delay = ctx.createDelay(1);
    this.delay.delayTime.value = 0.42;
    const feedback = ctx.createGain();
    feedback.gain.value = 0.38;
    this.delay.connect(feedback).connect(this.delay);
    this.delay.connect(this.out);

    this.nextTime = ctx.currentTime + 0.3;
    this.timer = setInterval(() => this.schedule(), 100);
  },

  // Plan the next notes a little ahead of time, so the rhythm stays steady.
  schedule() {
    const ctx = Sound.ctx;
    const beat = 0.62 - 0.28 * this.tension;
    while (this.nextTime < ctx.currentTime + 0.3) {
      const note = this.melody[this.step % this.melody.length];
      if (note) this.bell(440 * 2 ** ((note - 69) / 12), this.nextTime);
      // A heavy low pulse every 4 notes once things get bad.
      if (this.step % 4 === 0 && this.tension > 0.15) this.pulse(this.nextTime);
      if (this.step % 64 === 40) this.whisper(this.nextTime);
      this.step++;
      this.nextTime += beat;
    }
    this.filter.frequency.setTargetAtTime(180 + 500 * this.tension, ctx.currentTime, 2);
  },

  bell(freq, t) {
    const ctx = Sound.ctx;
    for (const [mult, vol] of [[1, 0.09], [2, 0.03], [3.01, 0.015]]) {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.type = mult === 1 ? "triangle" : "sine";
      o.frequency.value = freq * mult;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(vol, t + 0.01);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 1.6);
      o.connect(g);
      g.connect(this.out);
      g.connect(this.delay);
      o.start(t);
      o.stop(t + 1.7);
    }
  },

  pulse(t) {
    const ctx = Sound.ctx;
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.setValueAtTime(70, t);
    o.frequency.exponentialRampToValueAtTime(35, t + 0.4);
    g.gain.setValueAtTime(0.25 * this.tension, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.45);
    o.connect(g).connect(this.out);
    o.start(t);
    o.stop(t + 0.5);
  },

  // Two high detuned tones that swell and fade: a ghostly choir.
  whisper(t) {
    const ctx = Sound.ctx;
    for (const f of [1244, 1318]) {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = f;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.025, t + 1.5);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 4);
      o.connect(g);
      g.connect(this.delay);
      o.start(t);
      o.stop(t + 4.1);
    }
  },

  setTension(value) { this.tension = Math.max(0, Math.min(1, value)); },

  refresh() {
    if (!this.out) return;
    this.out.gain.setTargetAtTime(this.on && !Sound.muted ? 0.5 : 0, Sound.ctx.currentTime, 0.3);
  },
};

// Starting the sound also starts the music (browsers only allow it after a click).
const _soundStart = Sound.start.bind(Sound);
Sound.start = function () { _soundStart(); Music.start(); };

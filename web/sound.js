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
  heartbeat(volume) { this.tone(58, 0.14, "sine", volume, 40); this.tone(52, 0.16, "sine", volume * 0.8, 38, 0.2); },
  win() { [392, 494, 587, 784].forEach((f, i) => this.tone(f, 0.8, "triangle", 0.12, null, i * 0.18)); },
  lose() { [220, 196, 165, 110].forEach((f, i) => this.tone(f, 1.0, "sawtooth", 0.08, null, i * 0.3)); this.growl(); },
};

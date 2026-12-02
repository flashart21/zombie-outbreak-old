"""All the sounds and the music, made live with the browser's Web Audio API.

There are no audio files: every sound is built from oscillators (pure tones)
and filtered noise, then shaped with a volume envelope.
"""

import random

from js import Float32Array, window
from pyodide.ffi import to_js

from ui import dom


class SoundBox:
    def __init__(self):
        self.ctx = None
        self.muted = False
        self.white = None            # 3 seconds of white noise, made once
        self.music = None

    def start(self):
        """Browsers only allow sound after a click: create the audio engine then."""
        if self.ctx is None:
            engine = window.AudioContext or window.webkitAudioContext
            self.ctx = engine.new()
            rate = int(self.ctx.sampleRate)
            self.white = self.ctx.createBuffer(1, 3 * rate, rate)
            samples = [random.uniform(-1, 1) for _ in range(3 * rate)]
            self.white.copyToChannel(Float32Array.new(to_js(samples)), 0)
        if self.ctx.state == "suspended":
            self.ctx.resume()
        if self.music:
            self.music.start()

    def ready(self):
        return self.ctx is not None and not self.muted

    def tone(self, freq, duration, kind="sine", volume=0.2, slide_to=None, delay=0):
        """A short tone that can slide from one pitch to another."""
        if not self.ready():
            return
        t = self.ctx.currentTime + delay
        osc, gain = self.ctx.createOscillator(), self.ctx.createGain()
        osc.type = kind
        osc.frequency.setValueAtTime(freq, t)
        if slide_to:
            osc.frequency.exponentialRampToValueAtTime(slide_to, t + duration)
        gain.gain.setValueAtTime(volume, t)
        gain.gain.exponentialRampToValueAtTime(0.001, t + duration)
        osc.connect(gain).connect(self.ctx.destination)
        osc.start(t)
        osc.stop(t + duration)

    def noise(self, duration, freq, volume=0.2, kind="lowpass", delay=0):
        """A burst of filtered noise: hits, cracks, radio static."""
        if not self.ready():
            return
        t = self.ctx.currentTime + delay
        src, filt, gain = self.ctx.createBufferSource(), self.ctx.createBiquadFilter(), self.ctx.createGain()
        src.buffer = self.white
        filt.type = kind
        filt.frequency.value = freq
        gain.gain.setValueAtTime(volume, t)
        gain.gain.exponentialRampToValueAtTime(0.001, t + duration)
        src.connect(filt).connect(gain).connect(self.ctx.destination)
        src.start(t, random.uniform(0, max(0.0, 3 - duration)), duration)

    def growl(self):
        self.tone(110, 0.7, "sawtooth", 0.18, 42)
        self.noise(0.6, 350, 0.25)

    def bite(self):
        self.noise(0.12, 1200, 0.25, "bandpass")
        self.tone(220, 0.15, "square", 0.05, 120)

    def hammer(self):
        self.noise(0.07, 900, 0.5)
        self.noise(0.07, 900, 0.4, delay=0.16)

    def thud(self):
        self.tone(70, 0.15, "sine", 0.35, 40)
        self.noise(0.08, 300, 0.2)

    def crack(self):
        self.noise(0.35, 2500, 0.4, "highpass")
        self.tone(180, 0.3, "square", 0.08, 50)

    def radio(self):
        self.noise(0.4, 1800, 0.12, "bandpass")
        self.tone(1200, 0.05, "square", 0.03, None, 0.42)

    def plank(self):
        self.tone(520, 0.12, "triangle", 0.15)
        self.tone(780, 0.18, "triangle", 0.12, None, 0.1)

    def cure(self):
        """A rising chime: three tones climbing to signal a successful cure."""
        for i, (freq, length, vol) in enumerate([(523, 0.18, 0.14), (784, 0.22, 0.12), (1047, 0.30, 0.10)]):
            self.tone(freq, length, "triangle", vol, None, i * 0.14)

    def heartbeat(self, volume):
        self.tone(58, 0.14, "sine", volume, 40)
        self.tone(52, 0.16, "sine", volume * 0.8, 38, 0.2)

    def scream(self, delay=0, volume=0.09):
        """A human scream: a wobbly voice-like tone that rises then falls, plus breath."""
        if not self.ready():
            return
        ctx = self.ctx
        t = ctx.currentTime + delay
        base = 650 + random.random() * 350
        osc, vib = ctx.createOscillator(), ctx.createOscillator()
        depth, formant, gain = ctx.createGain(), ctx.createBiquadFilter(), ctx.createGain()
        osc.type = "sawtooth"
        osc.frequency.setValueAtTime(base, t)
        osc.frequency.linearRampToValueAtTime(base * 1.6, t + 0.25)
        osc.frequency.exponentialRampToValueAtTime(base * 0.6, t + 1.1)
        vib.frequency.value = 6 + random.random() * 3
        depth.gain.value = 35
        vib.connect(depth).connect(osc.frequency)
        formant.type = "bandpass"
        formant.frequency.value = 1300
        formant.Q.value = 3
        gain.gain.setValueAtTime(0.0001, t)
        gain.gain.exponentialRampToValueAtTime(volume, t + 0.08)
        gain.gain.exponentialRampToValueAtTime(0.0001, t + 1.15)
        osc.connect(formant).connect(gain).connect(ctx.destination)
        osc.start(t)
        vib.start(t)
        osc.stop(t + 1.2)
        vib.stop(t + 1.2)
        self.noise(0.9, 2200, volume * 0.6, "bandpass", delay)

    def thunder(self):
        """A sharp crack then a long low rumble."""
        self.noise(0.25, 3000, 0.35, "highpass")
        self.noise(2.8, 160, 0.5, "lowpass", 0.15)

    def crowd(self):
        for i in range(5):
            self.tone(180 + random.random() * 120, 0.5, "sawtooth", 0.025, None, i * 0.12)

    def win(self):
        for i, freq in enumerate([392, 494, 587, 784]):
            self.tone(freq, 0.8, "triangle", 0.12, None, i * 0.18)

    def lose(self):
        for i, freq in enumerate([220, 196, 165, 110]):
            self.tone(freq, 1.0, "sawtooth", 0.08, None, i * 0.3)
        self.growl()


class Music:
    """A dark drone, a music-box melody with an echo, and whispers.

    It speeds up and gets brighter as more of the campus is lost (`tension`).
    """

    # A minor with a raised 7th (G#): the classic "creepy music box" sound (MIDI notes).
    MELODY = [69, 72, 76, 81, 80, 76, 72, 71, 69, 72, 75, 76, 74, 71, 68, 69,
              64, 69, 72, 71, 68, 71, 74, 72, 69, 65, 64, 68, 71, 69, None, None]

    def __init__(self, sound):
        self.sound = sound
        self.on = True
        self.started = False
        self.tension = 0.0
        self.step = 0
        self.next_time = 0.0

    def volume(self):
        return 0.5 if self.on and not self.sound.muted else 0

    def start(self):
        ctx = self.sound.ctx
        if self.started or ctx is None:
            return
        self.started = True
        self.out = ctx.createGain()
        self.out.gain.value = self.volume()
        self.out.connect(ctx.destination)

        # Drone: detuned low saws through a slowly breathing low-pass filter.
        self.filter = ctx.createBiquadFilter()
        self.filter.type = "lowpass"
        self.filter.frequency.value = 180
        drone = ctx.createGain()
        drone.gain.value = 0.11
        for freq in (55, 55.6, 82.4):
            osc = ctx.createOscillator()
            osc.type = "sawtooth"
            osc.frequency.value = freq
            osc.connect(self.filter)
            osc.start()
        lfo, depth = ctx.createOscillator(), ctx.createGain()
        lfo.frequency.value = 0.08
        depth.gain.value = 90
        lfo.connect(depth).connect(self.filter.frequency)
        lfo.start()
        self.filter.connect(drone).connect(self.out)

        # Echo for the music box.
        self.echo = ctx.createDelay(1)
        self.echo.delayTime.value = 0.42
        feedback = ctx.createGain()
        feedback.gain.value = 0.38
        self.echo.connect(feedback).connect(self.echo)
        self.echo.connect(self.out)

        self.next_time = ctx.currentTime + 0.3
        dom.every(100, self.schedule)

    def schedule(self):
        """Plan the next notes a little ahead of time, so the rhythm stays steady."""
        ctx = self.sound.ctx
        beat = 0.62 - 0.28 * self.tension
        while self.next_time < ctx.currentTime + 0.3:
            note = self.MELODY[self.step % len(self.MELODY)]
            if note:
                self.bell(440 * 2 ** ((note - 69) / 12), self.next_time)
            if self.step % 4 == 0 and self.tension > 0.15:
                self.pulse(self.next_time)
            if self.step % 64 == 40:
                self.whisper(self.next_time)
            self.step += 1
            self.next_time += beat
        self.filter.frequency.setTargetAtTime(180 + 500 * self.tension, ctx.currentTime, 2)

    def bell(self, freq, t):
        ctx = self.sound.ctx
        for mult, vol in ((1, 0.09), (2, 0.03), (3.01, 0.015)):
            osc, gain = ctx.createOscillator(), ctx.createGain()
            osc.type = "triangle" if mult == 1 else "sine"
            osc.frequency.value = freq * mult
            gain.gain.setValueAtTime(0.0001, t)
            gain.gain.exponentialRampToValueAtTime(vol, t + 0.01)
            gain.gain.exponentialRampToValueAtTime(0.0001, t + 1.6)
            osc.connect(gain)
            gain.connect(self.out)
            gain.connect(self.echo)
            osc.start(t)
            osc.stop(t + 1.7)

    def pulse(self, t):
        ctx = self.sound.ctx
        osc, gain = ctx.createOscillator(), ctx.createGain()
        osc.frequency.setValueAtTime(70, t)
        osc.frequency.exponentialRampToValueAtTime(35, t + 0.4)
        gain.gain.setValueAtTime(0.25 * self.tension, t)
        gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.45)
        osc.connect(gain).connect(self.out)
        osc.start(t)
        osc.stop(t + 0.5)

    def whisper(self, t):
        """Two high detuned tones that swell and fade: a ghostly choir."""
        ctx = self.sound.ctx
        for freq in (1244, 1318):
            osc, gain = ctx.createOscillator(), ctx.createGain()
            osc.frequency.value = freq
            gain.gain.setValueAtTime(0.0001, t)
            gain.gain.exponentialRampToValueAtTime(0.025, t + 1.5)
            gain.gain.exponentialRampToValueAtTime(0.0001, t + 4)
            osc.connect(gain)
            gain.connect(self.echo)
            osc.start(t)
            osc.stop(t + 4.1)

    def set_tension(self, value):
        self.tension = max(0.0, min(1.0, value))

    def refresh(self):
        if self.started:
            self.out.gain.setTargetAtTime(self.volume(), self.sound.ctx.currentTime, 0.3)


sound = SoundBox()
music = Music(sound)
sound.music = music

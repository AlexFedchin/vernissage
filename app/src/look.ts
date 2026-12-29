// Photographic look: how each hour and weather mixes the rendered light layers. Mirrors studio/look.py.
export type V3 = [number, number, number];
export type Time = 'morning' | 'noon' | 'golden' | 'dusk' | 'night';
export type Weather = 'clear' | 'cloudy' | 'rain';
export const G = ['sun_am', 'sun_noon', 'sun_pm', 'sky', 'lamps', 'art'] as const;
type Preset = { wb: number; sun?: [number, V3]; sky: V3; lamps: number; art: number; out: V3; night: number; target: number; skyCol: V3; skyMix: number };
export const TIMES: Record<Time, Preset> = {
  morning: { wb: .62, sun: [0, [1, .84, .64]], sky: [.80, .88, 1], lamps: 0, art: 0, out: [1, .93, .84], night: 0, target: .92, skyCol: [1.5, 1.32, 1.12], skyMix: .35 },
  noon: { wb: .85, sun: [1, [1, .95, .87]], sky: [.95, .98, 1.03], lamps: 0, art: 0, out: [1, 1, 1], night: 0, target: 1, skyCol: [1, 1, 1], skyMix: 0 },
  golden: { wb: .42, sun: [2, [1, .66, .38]], sky: [.62, .56, .55], lamps: .18, art: 0, out: [1, .72, .46], night: 0, target: .92, skyCol: [2.4, 1.35, .62], skyMix: .55 },
  dusk: { wb: .80, sky: [.17, .20, .28], lamps: 1, art: 1, out: [.42, .56, .98], night: .35, target: .80, skyCol: [.26, .37, .72], skyMix: .85 },
  night: { wb: .82, sky: [.006, .0075, .011], lamps: 1, art: 1, out: [.004, .006, .012], night: 1, target: .78, skyCol: [0, 0, 0], skyMix: 0 },
};
export const lum = (c: ArrayLike<number>) => .2126 * c[0] + .7152 * c[1] + .0722 * c[2];

export interface Scene { time: Time; weather: Weather; lamps: number | null; spot: number | null }
export interface Mix { w: V3[]; outDay: V3; outNight: V3; desat: number; rain: number; skyCol: V3; skyMix: number }

export function mix(room: any, s: Scene): Mix {
  const t = TIMES[s.time], k = room.look ?? {}, cal: V3[] = G.map(g => room.cal[g]);
  const sunny = s.weather === 'clear' ? 1 : 0, w: V3[] = G.map(() => [0, 0, 0]);
  let sky = [...t.sky] as V3;
  if (s.weather !== 'clear') {
    const m = lum(sky) * (s.weather === 'cloudy' ? .9 : .62), c = s.weather === 'cloudy' ? [.97, 1, 1.03] : [.86, .96, 1.08];
    sky = c.map(x => x * m) as V3;
  }
  w[3] = sky;
  if (t.sun) w[t.sun[0]] = t.sun[1].map(x => x * sunny * (k.sun ?? 1)) as V3;
  const base = lum(cal[3]);
  const lampAuto = t.lamps + (s.weather === 'rain' && t.night === 0 ? .22 : 0);
  const lamp = s.lamps === null ? lampAuto : s.lamps * (t.night ? 1 : .75), art = s.spot === null ? t.art : s.spot * (t.night ? 1 : .9);
  const wl = lamp * base * .30 / Math.max(lum(cal[4]), 1e-5) * (k.lamps ?? 1), wa = art * base * .22 / Math.max(lum(cal[5]), 1e-5) * (k.art ?? 1);
  w[4] = t.night ? [wl, wl, wl] : [wl * .95, wl * .99, wl * 1.16];   // by day, lamps read less orange
  w[5] = [wa, wa, wa];
  const tot = [0, 1, 2].map(c => w.reduce((a, x, i) => a + x[c] * cal[i][c], 0)), E = Math.max(lum(tot), 1e-6);
  let wb = tot.map(x => (E / Math.max(x, 1e-6)) ** t.wb); const wl2 = lum(wb); wb = wb.map(x => x / wl2);
  // with every light off at night, let it be dark instead of over-exposing moonlight
  const ref = t.night ? Math.max(E, base * .12) : E;
  const ex = t.target * (k.exposure ?? 1) / ref;
  const W = w.map(x => x.map((v, c) => v * wb[c] * ex) as V3);
  const e = room.exterior, nightish = t.night >= .3, ve = nightish ? (e.nightview ?? 1) : ex * (e.view ?? .34), dim = s.weather === 'cloudy' ? .8 : s.weather === 'rain' ? .55 : 1;
  return {
    w: W, outDay: t.out.map(x => x * (1 - t.night) * ve * dim) as V3, outNight: [1, 1, 1].map(() => t.night * .35 * ve) as V3,
    desat: s.weather === 'clear' ? 0 : .55, rain: s.weather === 'rain' ? 1 : 0,
    skyCol: s.weather === 'clear' ? t.skyCol.map(x => x * ve * (t.night ? 1 : 1.6)) as V3 : t.night === 1 ? [.05, .06, .09] : t.night ? [.20, .25, .36] : s.weather === 'cloudy' ? [1.25, 1.3, 1.38] : [.86, .92, 1.02],
    skyMix: s.weather === 'clear' ? t.skyMix : t.night === 1 ? 0 : .85,
  };
}

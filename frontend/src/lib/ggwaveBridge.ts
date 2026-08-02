import type { HexagramNode, AvatarPayload } from './avatarProtocol';

export interface KitModelSet {
  kit_id: number;
  baseModel: number;
  maleModels_0: { id: number; type: number };
  femaleModels_0: { id: number; type: number };
  modelTranslate_0: number;
  modelTranslate_1: number;
  modelTranslate_2: number;
  rotation_0: number;
  rotation_1: number;
  model_zoom: number;
  big_value: [number, number];
  positions: [number, number, number, number, number, number];
  extra: Array<{
    type: number;
    key: string;
    intvalue: number;
    stringvalue: string | null;
  }>;
}

const KIT_CACHE = new Map<number, KitModelSet>();

export async function loadKit(hexId: number): Promise<KitModelSet> {
  const cached = KIT_CACHE.get(hexId);
  if (cached) return cached;

  const res = await fetch(`/datasets/kingwen_model_sets/kit_${hexId}.json`);
  if (!res.ok) throw new Error(`kit_${hexId}.json failed: ${res.status}`);
  const kit = (await res.json()) as KitModelSet;
  KIT_CACHE.set(hexId, kit);
  return kit;
}

export function kitToHexagramNode(kit: KitModelSet, phase = 'present'): HexagramNode {
  const extra = Object.fromEntries(kit.extra.map(e => [e.key, e]));
  const voidMask = kit.big_value[1] === 1;

  const voiceWeight = (extra['voiceWeight']?.intvalue ?? 5000) / 10000;
  const coherence = (extra['coherence']?.intvalue ?? 5000) / 10000;
  const chaos = (extra['chaos']?.intvalue ?? 5000) / 10000;
  const whimsy = (extra['whimsy']?.intvalue ?? 5000) / 10000;
  const darkTone = (extra['darkTone']?.intvalue ?? 3000) / 10000;
  const porosity = (extra['porosity']?.intvalue ?? 5000) / 10000;

  return {
    id: kit.kit_id,
    name: extra['name']?.stringvalue ?? `Hexagram ${kit.kit_id}`,
    unicode: extra['unicode']?.stringvalue ?? '',
    binary: extra['binary']?.stringvalue ?? '000000',
    x: kit.modelTranslate_0,
    y: kit.modelTranslate_1,
    z: kit.modelTranslate_2,
    radius: kit.model_zoom,
    color: vectorToColor({ voiceWeight, coherence, chaos, whimsy, darkTone, voidMask }),
    opacity: voidMask ? 0.4 : 0.6 + porosity * 0.3,
    phase,
    voiceWeight,
    coherence,
    chaos,
    whimsy,
    darkTone,
    porosity,
    void_mask: voidMask,
    hemisphere: extra['hemisphere']?.stringvalue ?? 'north',
    mobius_gamma: {
      real: kit.positions[3],
      imag: kit.positions[4],
      magnitude: kit.rotation_1,
      angle_deg: kit.rotation_0,
    },
    riemann_coords: { x: kit.modelTranslate_0, y: kit.modelTranslate_1, z: kit.modelTranslate_2 },
    latitude: 0,
    longitude: 0,
    live_bits: kit.big_value[0],
    scale_factor: 1.2 + (kit.big_value[0] / 6) * 1.4,
  };
}

export function vectorToColor(vec: {
  voiceWeight: number;
  coherence: number;
  chaos: number;
  whimsy: number;
  darkTone: number;
  voidMask?: boolean;
}): string {
  if (vec.voidMask) return '#1e293b';
  const r = Math.round(vec.chaos * 255);
  const g = Math.round(vec.coherence * 255);
  const b = Math.round(vec.darkTone * 255);
  return `rgb(${r},${g},${b})`;
}

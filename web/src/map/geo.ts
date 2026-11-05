// 지도 도형. 좌표는 원천 값(EPSG:4326 가정)을 그대로 쓴다(핸드오프 8장).

const R = 6371008.8; // 계약 공간 관계와 같은 지구 반지름(m)

/** 중심에서 반경 radiusM의 측지 원(다각형 테두리 좌표). */
export function geodesicCircle(lng: number, lat: number, radiusM: number, steps = 96): [number, number][] {
  const φ1 = (lat * Math.PI) / 180;
  const λ1 = (lng * Math.PI) / 180;
  const δ = radiusM / R;
  const out: [number, number][] = [];
  for (let i = 0; i <= steps; i++) {
    const θ = (2 * Math.PI * i) / steps;
    const φ2 = Math.asin(Math.sin(φ1) * Math.cos(δ) + Math.cos(φ1) * Math.sin(δ) * Math.cos(θ));
    const λ2 = λ1 + Math.atan2(Math.sin(θ) * Math.sin(δ) * Math.cos(φ1), Math.cos(δ) - Math.sin(φ1) * Math.sin(φ2));
    out.push([(λ2 * 180) / Math.PI, (φ2 * 180) / Math.PI]);
  }
  return out;
}

export function lngLat(p: { location: { lat: string; lng: string } | null }): [number, number] | null {
  if (!p.location) return null;
  return [Number(p.location.lng), Number(p.location.lat)];
}

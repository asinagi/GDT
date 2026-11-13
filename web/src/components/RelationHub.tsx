// 정지 허브 그림(핸드오프 6.6 RelationHub). 가운데 이 장소, 실선 = 같은 contentid 원천, 점선 = 주차 후보·동일 장소 후보,
// 선 없는 점선 원 = 미수집 원천. 노드 8개까지, 넘으면 "외 n건". 바탕 무늬·펄스·글로우 없음. 거리 숫자를 쓰지 않는다.
import type { PlaceDetail } from '../data/types';

export interface HubNode {
  label: string;
  kind: 'solid' | 'dashed' | 'none';
}

export function hubNodes(d: PlaceDetail): HubNode[] {
  const nodes: HubNode[] = [];
  const has = (s: string) => d.sources.includes(s as never);
  if (d.anchor_source === 'tourapi') {
    nodes.push(has('accessibility') ? { label: '무장애 · 같은 콘텐츠 ID', kind: 'solid' } : { label: '무장애 · 원천에 없음', kind: 'none' });
    const pet = d.cond.PET_ACCOMPANY;
    if (has('pettour')) nodes.push({ label: '반려동물 · 같은 콘텐츠 ID', kind: 'solid' });
    else if (pet?.status === 'NOT_COLLECTED') nodes.push({ label: '반려동물 · 조회 안 함', kind: 'none' });
  }
  for (const n of d.nearby_parking) nodes.push({ label: `${n.parking_name ?? '주차장'} · 후보 ${n.rank}`, kind: 'dashed' });
  for (const c of d.identity) nodes.push({ label: `${c.other_name ?? '다른 기록'} · 같은 장소일 수 있음`, kind: 'dashed' });
  for (const r of d.parking_of) nodes.push({ label: `${r.place_name ?? '장소'} · 후보 ${r.rank}`, kind: 'dashed' });
  return nodes;
}

export function hubAlt(d: PlaceDetail): string {
  const parts: string[] = [];
  if (d.nearby_parking.length) parts.push(`300m 안 공영주차장 후보 ${d.nearby_parking.length}곳(좌표계 미확인)`);
  if (d.parking_of.length) parts.push(`이 주차장을 근접 후보로 둔 장소 ${d.parking_of.length}곳`);
  if (d.identity.length) parts.push(`같은 장소일 수 있는 기록 ${d.identity.length}건(미검토)`);
  if (d.anchor_source === 'tourapi') {
    parts.push(d.sources.includes('accessibility') ? '무장애 자료가 같은 콘텐츠 ID로 연결됨' : '무장애 자료 없음');
    if (d.sources.includes('pettour')) parts.push('반려동물 자료가 같은 콘텐츠 ID로 연결됨');
    else if (d.cond.PET_ACCOMPANY?.status === 'NOT_COLLECTED') parts.push('반려동물 정보 미수집');
  }
  return `${d.name}에 연결된 자료: ${parts.length ? parts.join(', ') : '연결된 자료가 없습니다'}.`;
}

export function RelationHub({ d, width = 392, height = 220 }: { d: PlaceDetail; width?: number; height?: number }) {
  const all = hubNodes(d);
  const nodes = all.slice(0, 8);
  const more = all.length - nodes.length;
  const cx = width / 2;
  const cy = height / 2;
  const right = nodes.filter((_, i) => i % 2 === 0);
  const left = nodes.filter((_, i) => i % 2 === 1);
  const place = (side: HubNode[], dir: 1 | -1) =>
    side.map((n, i) => {
      const t = side.length === 1 ? 0.5 : i / (side.length - 1);
      const y = 28 + t * (height - 56);
      const x = cx + dir * (width * 0.27 + Math.abs(y - cy) * 0.12);
      return { ...n, x, y, dir };
    });
  const pts = [...place(right, 1), ...place(left, -1)];
  const name = d.name.length > 11 ? `${d.name.slice(0, 10)}…` : d.name;
  const fs = width > 450 ? 14 : 13;
  return (
    <figure className="hub">
      <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label={hubAlt(d)} className="hub__svg">
        {pts.map((p, i) =>
          p.kind === 'none' ? null : (
            <line key={`l${i}`} x1={cx} y1={cy} x2={p.x} y2={p.y} className={p.kind === 'solid' ? 'hub__line' : 'hub__line hub__line--dash'} />
          ),
        )}
        {pts.map((p, i) => (
          <g key={`n${i}`}>
            <circle cx={p.x} cy={p.y} r={6} className={`hub__dot hub__dot--${p.kind}`} />
            <text x={p.x + p.dir * 11} y={p.y + 4} textAnchor={p.dir === 1 ? 'start' : 'end'} className="hub__label" fontSize={fs}>
              {p.label.length > 16 ? `${p.label.slice(0, 15)}…` : p.label}
            </text>
          </g>
        ))}
        <rect x={cx - 64} y={cy - 18} width={128} height={36} rx={8} className="hub__center" />
        <text x={cx} y={cy + 5} textAnchor="middle" className="hub__centerlabel" fontSize={fs}>
          {name}
        </text>
      </svg>
      {more > 0 && <p className="hub__more muted">외 {more}건</p>}
      {all.length === 0 && <p className="muted">연결된 자료가 없습니다.</p>}
    </figure>
  );
}

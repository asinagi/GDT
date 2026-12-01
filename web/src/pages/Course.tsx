// 예전 주소 /course 는 장소 찾기 화면의 코스 추천(오른쪽 패널)으로 넘긴다.
// /course?q=문장&acc=first → /places?acc=first&cq=문장 (필터·축제·경로 값은 그대로)
import { Navigate, useSearchParams } from 'react-router';

export default function CourseRedirect() {
  const [params] = useSearchParams();
  const next = new URLSearchParams();
  for (const k of ['type', 'acc', 'parking', 'pet', 'route', 'fest']) {
    const v = params.get(k);
    if (v) next.set(k, v);
  }
  const q = params.get('q') ?? params.get('cq');
  if (q) next.set('cq', q);
  const s = next.toString();
  return <Navigate to={`/places${s ? `?${s}` : ''}`} replace />;
}

// 군산 축제 팝업(팀 시안 popup.html을 옮김). 장소 찾기 화면에 들어가면 뜬다.
// "코스에 추가하기"로 고른 축제는 위쪽 검색창에 여행 문장을 넣어 만든 경로 1~3에 모두 들어간다.
// 지난 축제도 '종료'로 보여 주고 넣을 수 있다.
import { useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';
import { STATUS_LABEL, festivalPeriod, festivalStatus, loadFestivals, shortId, type Festival, type FestivalPick } from './festival';
import { hideToday } from './popupPref';
import '../styles/course.css';

export function FestivalPopup({ festivals, picks, courseOpen, onToggle, onClose }: {
  festivals: Festival[];
  picks: FestivalPick[];
  /** 지금 코스 패널이 열려 있는지(안내 문구만 달라진다) */
  courseOpen: boolean;
  onToggle: (id: string, add: boolean) => void;
  onClose: () => void;
}) {
  const [hide, setHide] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const close = () => {
    if (hide) hideToday();
    onClose();
  };
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    box.current?.querySelector<HTMLElement>('.fest-card button')?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault(); // 장소 상세 닫기 등 다른 Esc 동작과 겹치지 않게
        close();
      }
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
      prev?.focus();
    };
  }, [hide]);

  const anyEnded = festivals.some((f) => festivalStatus(f) === 'ended');
  return (
    <div className="fest-overlay" onMouseDown={(e) => e.target === e.currentTarget && close()}>
      <div className="fest-box" role="dialog" aria-modal="true" aria-labelledby="fest-title" ref={box}>
        <button type="button" className="fest-close" onClick={close} aria-label="축제 팝업 닫기">
          <X size={20} aria-hidden />
        </button>
        <div className="fest-head">
          <h2 id="fest-title">🎉 군산 축제를 코스에 넣어 보세요</h2>
          <p>
            {courseOpen
              ? '고른 축제를 경로 1~3에 모두 넣고 운전 동선을 다시 짭니다.'
              : '고른 축제는 위쪽 검색창에 여행 문장(예: 부모님과 역사 박물관)을 넣어 만든 경로 1~3에 들어갑니다.'}
            {anyEnded && ' 지난 축제도 장소는 그대로라 넣을 수 있습니다.'}
          </p>
        </div>
        <ul className="fest-grid">
          {festivals.map((f) => {
            const sid = shortId(f.id);
            const st = festivalStatus(f);
            const added = picks.includes(sid);
            return (
              <li key={f.id} className={`fest-card${added ? ' is-added' : ''}`}>
                <div>
                  <h3>
                    <span aria-hidden>{f.emoji}</span> {f.name}
                  </h3>
                  <p>
                    <strong>기간:</strong> {festivalPeriod(f)} <span className={`fest-status fest-status--${st}`}>{STATUS_LABEL[st]}</span>
                  </p>
                  <p>
                    <strong>장소:</strong> {f.venue || f.addr}
                  </p>
                  {f.parking && (
                    <p>
                      <strong>주차:</strong> 공영 {f.parking.name} {f.parking.distance_m}m
                    </p>
                  )}
                  {f.desc && <p className="fest-desc">{f.desc}</p>}
                </div>
                <button type="button" className={`fest-add${added ? ' is-added' : ''}`} aria-pressed={added} onClick={() => onToggle(sid, !added)}>
                  {added ? '코스에서 빼기' : '코스에 추가하기'}
                </button>
              </li>
            );
          })}
        </ul>
        <div className="fest-foot">
          <label>
            <input type="checkbox" checked={hide} onChange={(e) => setHide(e.target.checked)} /> 오늘 하루 보지 않기
          </label>
          <button type="button" className="linkbtn" onClick={close}>
            {picks.length ? `${picks.length}개 담고 닫기` : '그냥 닫기'}
          </button>
        </div>
      </div>
    </div>
  );
}

/** 장소 찾기 화면에서 지연 불러오기로 쓰는 입구: 축제 목록을 받아 팝업을 띄운다(목록이 비면 아무것도 그리지 않는다). */
export default function FestivalEntry(props: Omit<Parameters<typeof FestivalPopup>[0], 'festivals'>) {
  const [festivals, setFestivals] = useState<Festival[] | null>(null);
  useEffect(() => {
    loadFestivals().then((d) => setFestivals(d.festivals), () => setFestivals([]));
  }, []);
  if (!festivals?.length) return null;
  return <FestivalPopup festivals={festivals} {...props} />;
}

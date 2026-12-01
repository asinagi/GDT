import { Suspense, lazy } from 'react';
import { createBrowserRouter, RouterProvider, useRouteError } from 'react-router';
import { PageShell } from './components/AppShell';
import { LoadingState, NotFoundState } from './components/Common';
import { ExploreRoute } from './pages/Explore';
import HomePage from './pages/Home';

const PlaceDataPage = lazy(() => import('./pages/PlaceData'));
const GuidePage = lazy(() => import('./pages/Guide'));
const CoursePage = lazy(() => import('./pages/Course'));
const DataPages = () => import('./pages/Data');
const DataLayout = lazy(() => DataPages().then((m) => ({ default: m.DataLayout })));
const DataHome = lazy(() => DataPages().then((m) => ({ default: m.DataHome })));
const DatasetsPage = lazy(() => DataPages().then((m) => ({ default: m.DatasetsPage })));
const LinksPage = lazy(() => DataPages().then((m) => ({ default: m.LinksPage })));
const FormatsPage = lazy(() => DataPages().then((m) => ({ default: m.FormatsPage })));
const CoveragePage = lazy(() => DataPages().then((m) => ({ default: m.CoveragePage })));
const ColumnsPage = lazy(() => DataPages().then((m) => ({ default: m.ColumnsPage })));
const QualityPage = lazy(() => DataPages().then((m) => ({ default: m.QualityPage })));
const PlannedPage = lazy(() => DataPages().then((m) => ({ default: m.PlannedPage })));

const wait = (el: React.ReactNode) => <Suspense fallback={<LoadingState />}>{el}</Suspense>;

function RouteError() {
  const err = useRouteError();
  return (
    <PageShell variant="doc">
      <div className="wrap wrap--doc">
        <div className="state" role="alert">
          <p className="state__title">화면을 그리지 못했습니다.</p>
          <p className="muted">{err instanceof Error ? err.message : String(err)}</p>
          <a className="link" href="/">홈으로</a>
        </div>
      </div>
    </PageShell>
  );
}

function NotFoundPage() {
  return (
    <PageShell variant="doc">
      <div className="wrap wrap--doc">
        <NotFoundState what="이 주소의 화면이 없습니다" />
      </div>
    </PageShell>
  );
}

const router = createBrowserRouter([
  {
    errorElement: <RouteError />,
    children: [
      { path: '/', element: <HomePage /> },
      { path: '/places', element: <ExploreRoute /> },
      { path: '/places/:placeId', element: <ExploreRoute /> },
      { path: '/places/:placeId/data', element: wait(<PlaceDataPage />) },
      {
        path: '/data',
        element: wait(<DataLayout />),
        children: [
          { index: true, element: wait(<DataHome />) },
          { path: 'datasets', element: wait(<DatasetsPage />) },
          { path: 'links', element: wait(<LinksPage />) },
          { path: 'formats', element: wait(<FormatsPage />) },
          { path: 'coverage', element: wait(<CoveragePage />) },
          { path: 'columns', element: wait(<ColumnsPage />) },
          { path: 'quality', element: wait(<QualityPage />) },
          { path: ':featureId', element: wait(<PlannedPage />) },
        ],
      },
      { path: '/course', element: wait(<CoursePage />) },
      { path: '/guide', element: wait(<GuidePage />) },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]);

export default function App() {
  return <RouterProvider router={router} />;
}

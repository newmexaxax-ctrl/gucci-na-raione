import StickyPortalReveal from './StickyPortalReveal';
import ScooterViewer from './ScooterViewer';
import { AfterPortal } from './ScrollSections';

export default function App() {
  return (
    <main id="top">
      <StickyPortalReveal
        word="Привет"
        letter={1}
        background={<iframe src={`${import.meta.env.BASE_URL}assets/scooter-ascii.html`} title="Анимированный ASCII-арт" tabIndex={-1} />}
        weight={900}
        length={1.65}
      >
        <ScooterViewer />
      </StickyPortalReveal>
      <AfterPortal />
    </main>
  );
}

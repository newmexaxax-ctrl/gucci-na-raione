import { createRoot } from 'react-dom/client';
import '@fontsource-variable/onest';
import App from './App';
import './site.css';

history.scrollRestoration = 'manual';
window.scrollTo(0, 0);
createRoot(document.getElementById('root')!).render(<App />);

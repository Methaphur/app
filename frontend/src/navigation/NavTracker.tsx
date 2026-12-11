import { useEffect } from 'react';
import { useLocation, useNavigate, useNavigationType } from 'react-router-dom';
import { reportUse } from '../utils/usage';
import { historyIndex, useNavStore } from './navStore';

/** Keeps the app's record of the history in step with the browser's. */
export default function NavTracker() {
  const { pathname, key } = useLocation();
  const action = useNavigationType();
  const navigate = useNavigate();

  useEffect(() => {
    useNavStore.getState().record(action, historyIndex(), pathname);
    reportUse(pathname);
    // Going back past some pages, to then go on to another.
    const { then, setThen } = useNavStore.getState();
    if (action === 'POP' && then !== null) {
      setThen(null);
      navigate(then);
    }
    // The key changes even when the same page is opened again.
  }, [pathname, key, action, navigate]);

  return null;
}

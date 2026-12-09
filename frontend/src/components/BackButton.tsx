import { App } from '@capacitor/app';
import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { closeModal, closePanel, decideBack, hasPanel, HOME, topModal } from '../navigation/back';
import { canGoBack } from '../navigation/history';
import { useNavStore } from '../navigation/navStore';

/** In the Android app, makes the back button and gesture go back rather than close the app. */
export default function BackButton() {
  const navigate = useNavigate();
  // Listening once, so that a press can't reach two listeners while one replaces the other.
  const latest = useRef(navigate);
  useEffect(() => {
    latest.current = navigate;
  });

  useEffect(() => {
    const listener = App.addListener('backButton', () => {
      const modal = topModal();
      const step = decideBack({
        modal: modal !== null,
        panel: hasPanel(),
        canGoBack: canGoBack(useNavStore.getState().history),
        pathname: window.location.pathname,
      });
      if (step === 'close-modal') closeModal(modal!);
      else if (step === 'close-panel') closePanel();
      else if (step === 'back') latest.current(-1);
      else if (step === 'home') latest.current(HOME, { replace: true });
      // As Android does itself: the app keeps its place for when it's opened again.
      else App.minimizeApp();
    });
    return () => {
      listener.then((handle) => handle.remove());
    };
  }, []);

  return null;
}

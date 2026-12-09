import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useAuth } from '@/auth/context';
import { applyLook, clearLook, defaultLookFor, isOffered, LOOK_IDS, type LookId } from './looks';

interface LookValue {
  look: LookId;
  setLook: (id: LookId) => void;
  /** The Squad root element, so portalled menus stay inside the look's variables. */
  root: HTMLElement | null;
}
const LookContext = createContext<LookValue>({ look: 'night', setLook: () => {}, root: null });
export const useLook = () => useContext(LookContext);

const storageKey = (userId: string) => `squad.look.${userId}`;
/** The look last chosen on this device, by anyone: sign-in opens in it, before anyone is known (look batch 3). */
export const LAST_LOOK_KEY = 'squad.look.last';

/** The look sign-in shows: the one last chosen on this device if it is offered, else Night. */
export function lastLook(): LookId {
  try {
    const value = localStorage.getItem(LAST_LOOK_KEY) as LookId | null;
    return value && LOOK_IDS.includes(value) && isOffered(value) ? value : 'night';
  } catch {
    return 'night';
  }
}

function remembered(userId: string | undefined): LookId | null {
  if (!userId) return null;
  try {
    const value = localStorage.getItem(storageKey(userId));
    if (!LOOK_IDS.includes(value as LookId)) return null;
    // a look hidden from the picker (it has not passed a contrast scan) falls back to Night
    return isOffered(value as LookId) ? (value as LookId) : 'night';
  } catch {
    return null;
  }
}

export function LookProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const userId = user?.id;
  const role = user?.role ?? '';
  const [root, setRoot] = useState<HTMLElement | null>(null);
  // A choice made in this session belongs to the person who made it; anyone else re-resolves from storage, then role.
  const [picked, setPicked] = useState<{ userId: string | undefined; id: LookId } | null>(null);
  const resolved = useMemo(() => remembered(userId) ?? defaultLookFor(role), [userId, role]);
  const look = picked && picked.userId === userId ? picked.id : resolved;

  useEffect(() => {
    if (!root) return;
    applyLook(look, root);
    return () => clearLook(root);
  }, [look, root]);

  const setLook = useCallback(
    (wanted: LookId) => {
      const id = isOffered(wanted) ? wanted : 'night';
      setPicked({ userId, id });
      try {
        if (userId) localStorage.setItem(storageKey(userId), id);
        localStorage.setItem(LAST_LOOK_KEY, id);
      } catch {
        /* a blocked store only means the choice is not remembered */
      }
    },
    [userId],
  );
  const value = useMemo(() => ({ look, setLook, root }), [look, setLook, root]);
  return (
    <LookContext.Provider value={value}>
      <div className="sq-root" ref={setRoot}>
        {children}
      </div>
    </LookContext.Provider>
  );
}

import AsyncStorage from "@react-native-async-storage/async-storage";
import { createContext, useContext, useEffect, useState, useSyncExternalStore, type ReactNode } from "react";
import { createSessionStore } from "./session-store";

const Context = createContext<ReturnType<typeof createSessionStore> | null>(null);
export function SessionProvider({ children }: { children: ReactNode }) {
  const [store] = useState(() => createSessionStore(AsyncStorage));
  useEffect(() => { void store.hydrate(); }, [store]);
  return <Context.Provider value={store}>{children}</Context.Provider>;
}
export function useSession() {
  const store = useContext(Context);
  if (!store) throw new Error("SessionProvider is required");
  const state = useSyncExternalStore(store.subscribe, store.snapshot, store.snapshot);
  return { ...state, update: store.update };
}

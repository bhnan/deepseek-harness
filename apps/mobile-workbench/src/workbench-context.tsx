/** Shared workbench state: one reducer instance provided to every page. */

import { createContext, useContext, useEffect, useReducer, useRef, type Dispatch, type ReactElement, type ReactNode } from 'react'
import {
  initialWorkbenchState,
  reduceWorkbench,
  type WorkbenchAction,
  type WorkbenchState,
} from './state/workbench.ts'
import { SYNTHETIC_SESSIONS } from './data/synthetic.ts'

const WorkbenchStateContext = createContext<WorkbenchState>(initialWorkbenchState)
const WorkbenchDispatchContext = createContext<Dispatch<WorkbenchAction> | undefined>(undefined)

/**
 * Provide the app-wide workbench state; loads the synthetic drawer set on first
 * mount. A mount effect (not Taro's launch hook, which is App-entry-only) keeps
 * the provider legal anywhere in the tree.
 */
export function WorkbenchProvider(props: { children: ReactNode }): ReactElement {
  const [state, dispatch] = useReducer(reduceWorkbench, initialWorkbenchState)
  const booted = useRef(false)
  useEffect(() => {
    if (booted.current) return
    booted.current = true
    dispatch({ type: 'sessionsLoaded', sessions: SYNTHETIC_SESSIONS })
  }, [])
  return (
    <WorkbenchStateContext.Provider value={state}>
      <WorkbenchDispatchContext.Provider value={dispatch}>{props.children}</WorkbenchDispatchContext.Provider>
    </WorkbenchStateContext.Provider>
  )
}

/** Read the workbench state. */
export function useWorkbenchState(): WorkbenchState {
  return useContext(WorkbenchStateContext)
}

/** Read the workbench dispatcher; present because every page renders under the provider. */
export function useWorkbenchDispatch(): Dispatch<WorkbenchAction> {
  const dispatch = useContext(WorkbenchDispatchContext)
  if (dispatch === undefined) throw new Error('workbench dispatch used outside WorkbenchProvider')
  return dispatch
}

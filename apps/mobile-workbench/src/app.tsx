/** Workbench application entry: installs the shared workbench state over every page. */

import type { ReactElement, ReactNode } from 'react'
import { WorkbenchProvider } from './workbench-context.tsx'
import './app.css'

/** Boot the app; the provider owns launch-time loading. */
export default function App(props: { children?: ReactNode }): ReactElement {
  return <WorkbenchProvider>{props.children}</WorkbenchProvider>
}

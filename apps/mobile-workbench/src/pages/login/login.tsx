/** Login page: wx.login → gateway code2session → mobile token, then enter the workbench. */

import { View, Text, Button } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'
import { useState, type ReactElement } from 'react'
import { loginWithCode, loadSession, callRpc, type MobileSession } from '../../api/gateway.ts'
import './login.css'

/** The login page. */
export default function Login(): ReactElement {
  const [status, setStatus] = useState<'idle' | 'logging-in' | 'done' | 'error'>('idle')
  const [detail, setDetail] = useState('')
  const [session, setSession] = useState<MobileSession | undefined>(loadSession())
  const [sessionsSummary, setSessionsSummary] = useState('')

  useDidShow(() => {
    setSession(loadSession())
  })

  const signIn = (): void => {
    setStatus('logging-in')
    setDetail('')
    Taro.login({
      success: (loginResult) => {
        if (!loginResult.code) {
          setStatus('error')
          setDetail('wx.login 未返回 code')
          return
        }
        loginWithCode(loginResult.code)
          .then((loggedIn) => {
            setSession(loggedIn)
            setStatus('done')
            setDetail(`token 前 8 位 ${loggedIn.token.slice(0, 8)}…,过期 ${new Date(loggedIn.expiresAt).toLocaleTimeString()}`)
          })
          .catch((error: unknown) => {
            setStatus('error')
            setDetail(error instanceof Error ? error.message : JSON.stringify(error))
          })
      },
      fail: (failure) => {
        setStatus('error')
        setDetail(`wx.login 失败:${failure.errMsg}`)
      },
    })
  }

  const probeSessions = (): void => {
    callRpc('session/list', {})
      .then((envelope) => {
        if (envelope.result.ok) {
          const items = (envelope.result.value as { items?: readonly unknown[] }).items ?? []
          setSessionsSummary(`真实 session/list 成功:${items.length} 个会话`)
        } else {
          setSessionsSummary(`session/list 业务错误:${envelope.result.error.code}`)
        }
      })
      .catch((error: unknown) => setSessionsSummary(`session/list 失败:${error instanceof Error ? error.message : String(error)}`))
  }

  return (
    <View className='login-page'>
      <Text className='login-title'>DSH 随身工作台</Text>
      <Text className='login-subtitle'>登录后连接你的 DSH 会话</Text>
      <Button className='login-button' disabled={status === 'logging-in'} onClick={signIn}>
        {status === 'logging-in' ? '登录中…' : '微信一键登录'}
      </Button>
      {detail !== '' ? <Text className={status === 'error' ? 'login-detail login-detail-error' : 'login-detail'}>{detail}</Text> : null}
      {session !== undefined ? (
        <View className='login-probe'>
          <Button onClick={probeSessions}>探测真实会话列表</Button>
          {sessionsSummary !== '' ? <Text className='login-detail'>{sessionsSummary}</Text> : null}
        </View>
      ) : null}
    </View>
  )
}

import { useState, type FormEvent } from 'react'
import './Connected.css'
import { registerAccount } from './pipeline'

export default function RegisterPanel() {
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    setBusy(true)
    try {
      await registerAccount(
        String(data.get('name')),
        String(data.get('email')),
        String(data.get('password')),
        data.get('role') === 'pharmacy_admin' ? 'pharmacy_admin' : 'user',
      )
      setMessage('Account created. You can now sign in above.')
      form.reset()
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Registration failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="cdx-register" aria-label="Create an account">
      <h3>New here? Create an account</h3>
      <form onSubmit={submit} className="cdx-row">
        <input name="name" placeholder="Full name" required minLength={2} />
        <input name="email" type="email" placeholder="Email address" required />
        <input name="password" type="password" placeholder="Password (min 8 characters)" required minLength={8} />
        <select name="role" defaultValue="user" aria-label="Account type">
          <option value="user">Personal</option>
          <option value="pharmacy_admin">Pharmacy</option>
        </select>
        <button type="submit" disabled={busy}>{busy ? 'Creating…' : 'Create account'}</button>
      </form>
      {message && <p className="cdx-note" role="status">{message}</p>}
    </section>
  )
}

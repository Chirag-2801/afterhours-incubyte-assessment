import { useEffect, useMemo, useState } from 'react'
import { ArrowDownRight, ArrowRight, CalendarDays, Check, ChevronDown, Clock3, Compass, LogOut, MapPin, Menu, Minus, Plus, Search, Sparkles, Ticket, X } from 'lucide-react'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'
const categories = ['All events', 'Concert', 'Conference', 'Sports', 'Theatre']
const money = value => `₹${Number(value).toLocaleString('en-IN')}`
const dateParts = value => {
  const d = new Date(value)
  return { day: new Intl.DateTimeFormat('en-IN', { day: '2-digit' }).format(d), month: new Intl.DateTimeFormat('en-IN', { month: 'short' }).format(d).toUpperCase(), full: new Intl.DateTimeFormat('en-IN', { weekday: 'short', day: 'numeric', month: 'short' }).format(d), time: new Intl.DateTimeFormat('en-IN', { hour: 'numeric', minute: '2-digit' }).format(d) }
}
const palettes = { Concert: 'concert', Conference: 'conference', Sports: 'sports', Theatre: 'theatre' }
const art = { Concert: '✳', Conference: '⌘', Sports: '◉', Theatre: '✺' }

async function request(path, options = {}, token = '') {
  const response = await fetch(`${API}${path}`, { ...options, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers } })
  if (response.status === 204) return null
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || 'Something went wrong. Please try again.')
  return data
}

export default function App() {
  const [events, setEvents] = useState([])
  const [token, setToken] = useState(() => localStorage.getItem('afterhours-token') || '')
  const [user, setUser] = useState(() => JSON.parse(localStorage.getItem('afterhours-user') || 'null'))
  const [bookings, setBookings] = useState([])
  const [view, setView] = useState('discover')
  const [category, setCategory] = useState('All events')
  const [query, setQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [authOpen, setAuthOpen] = useState(false)
  const [authMode, setAuthMode] = useState('login')
  const [selected, setSelected] = useState(null)
  const [tickets, setTickets] = useState(1)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [adminOpen, setAdminOpen] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [loading, setLoading] = useState(true)

  const loadEvents = async (filters = {}) => {
    setLoading(true)
    try {
      const params = new URLSearchParams()
      if (filters.q) params.set('q', filters.q)
      if (filters.category && filters.category !== 'All events') params.set('category', filters.category)
      setEvents(await request(`/events${params.size ? `/search?${params}` : ''}`))
      setError('')
    } catch (e) { setError(e.message) } finally { setLoading(false) }
  }

  useEffect(() => { loadEvents() }, [])
  useEffect(() => { if (view === 'bookings' && token) request('/bookings/me', {}, token).then(setBookings).catch(e => setError(e.message)) }, [view, token])
  const visibleEvents = useMemo(() => events, [events])

  const doSearch = e => { e?.preventDefault(); setSearching(Boolean(query)); loadEvents({ q: query.trim(), category }) }
  const chooseCategory = value => { setCategory(value); loadEvents({ q: query.trim(), category: value }) }
  const notify = message => { setNotice(message); window.setTimeout(() => setNotice(''), 3600) }

  async function submitAuth(e) {
    e.preventDefault(); const form = new FormData(e.currentTarget)
    const payload = Object.fromEntries(form.entries())
    try {
      const result = await request(`/auth/${authMode === 'login' ? 'login' : 'register'}`, { method: 'POST', body: JSON.stringify(payload) })
      setToken(result.token); setUser(result.user); localStorage.setItem('afterhours-token', result.token); localStorage.setItem('afterhours-user', JSON.stringify(result.user)); setAuthOpen(false); setError(''); notify(`Good to have you here, ${result.user.name.split(' ')[0]}.`)
    } catch (e) { setError(e.message) }
  }

  async function confirmBooking() {
    if (!token) { setSelected(null); setAuthOpen(true); return }
    try { await request(`/events/${selected.id}/book`, { method: 'POST', body: JSON.stringify({ tickets }) }, token); setSelected(null); await loadEvents({ q: query, category }); notify('You’re in. Your tickets are confirmed!') }
    catch (e) { setError(e.message) }
  }
  async function cancelBooking(id) {
    try { await request(`/bookings/${id}/cancel`, { method: 'POST' }, token); setBookings(await request('/bookings/me', {}, token)); await loadEvents({ q: query, category }); notify('Booking cancelled. Your seats are back.') }
    catch (e) { setError(e.message) }
  }
  function signOut() { setToken(''); setUser(null); localStorage.removeItem('afterhours-token'); localStorage.removeItem('afterhours-user'); setView('discover'); notify('You’ve been signed out.') }

  async function saveEvent(e, existing = null) {
    e.preventDefault(); const values = Object.fromEntries(new FormData(e.currentTarget).entries()); values.price = Number(values.price); values.seats = Number(values.seats); values.starts_at = new Date(values.starts_at).toISOString()
    try { await request(existing ? `/events/${existing.id}` : '/events', { method: existing ? 'PUT' : 'POST', body: JSON.stringify(values) }, token); setAdminOpen(false); await loadEvents(); notify(existing ? 'Event updated.' : 'Event added.') }
    catch (err) { setError(err.message) }
  }
  async function adminAction(path, method, body = null) {
    try { await request(path, { method, ...(body ? { body: JSON.stringify(body) } : {}) }, token); await loadEvents(); notify(method === 'DELETE' ? 'Event removed.' : 'Seats added.') } catch (e) { setError(e.message) }
  }

  return <div className="app-shell">
    <header className="topbar">
      <a className="brand" href="#top" onClick={() => setView('discover')}><span className="brand-mark"><Sparkles size={18} /></span><span>afterhours<span className="brand-period">.</span></span></a>
      <nav className={`nav-links ${mobileOpen ? 'nav-open' : ''}`}>
        <button className={view === 'discover' ? 'nav-link active' : 'nav-link'} onClick={() => { setView('discover'); setMobileOpen(false) }}>Discover</button>
        {token && <button className={view === 'bookings' ? 'nav-link active' : 'nav-link'} onClick={() => { setView('bookings'); setMobileOpen(false) }}>My tickets</button>}
        {user?.role === 'admin' && <button className="nav-link admin-nav" onClick={() => setAdminOpen(true)}>Manage events <ChevronDown size={14}/></button>}
      </nav>
      <div className="top-actions">
        {user ? <><span className="avatar">{user.name.split(' ').map(x => x[0]).slice(0,2).join('')}</span><span className="welcome-name">Hey, {user.name.split(' ')[0]}</span><button className="icon-button" title="Sign out" onClick={signOut}><LogOut size={17}/></button></> : <><button className="login-link" onClick={() => { setAuthMode('login'); setAuthOpen(true) }}>Log in</button><button className="button button-dark small-button" onClick={() => { setAuthMode('register'); setAuthOpen(true) }}>Get started <ArrowRight size={15}/></button></>}
      </div>
      <button className="mobile-menu" onClick={() => setMobileOpen(!mobileOpen)} aria-label="Toggle menu"><Menu size={20}/></button>
    </header>

    {view === 'discover' ? <main id="top">
      <section className="hero">
        <div className="hero-copy"><div className="eyebrow"><span className="live-dot"/> THE CITY IS CALLING</div><h1>Make room<br/>for <em>something</em><br/>good.</h1><p className="hero-note">The best nights don’t happen by accident.<br className="desktop-break"/> Find the thing you’ll be talking about tomorrow.</p><a href="#events" className="hero-cta">Find your next thing <span><ArrowDownRight size={18}/></span></a><div className="hero-footnote"><div className="avatar-stack"><i>J</i><i>A</i><i>R</i><i>+</i></div><span>Good plans, made easy.</span></div></div>
        <div className="hero-visual"><div className="hero-photo"><div className="photo-gradient"/><div className="photo-orbit orbit-one"/><div className="photo-orbit orbit-two"/><div className="sun-disc"/><span className="photo-caption">MUMBAI, AFTER DARK</span><span className="hero-star star-a">✳</span><span className="hero-star star-b">✳</span><div className="float-card"><span className="float-card-kicker">UP NEXT</span><div className="float-card-main"><div className="mini-date"><b>16</b><small>JAN</small></div><div><b>Afterglow</b><small>Live in Mumbai</small></div><ArrowRight size={17}/></div></div></div><div className="visual-note"><Compass size={14}/> A little closer to the good stuff</div></div>
      </section>
      <section className="events-section" id="events">
        <div className="section-heading"><div><div className="eyebrow muted-eyebrow">A GOOD PLACE TO START</div><h2>Plans worth <em>making.</em></h2></div><span className="event-count"><span className="live-dot"/> {events.length} things happening soon</span></div>
        <div className="discovery-bar"><form className="search-box" onSubmit={doSearch}><Search size={18}/><label className="sr-only" htmlFor="event-search">Search events</label><input id="event-search" value={query} onChange={e => setQuery(e.target.value)} placeholder="An artist, a place, a feeling…"/><button aria-label="Search"><ArrowRight size={17}/></button></form><div className="category-tabs">{categories.map(c => <button key={c} onClick={() => chooseCategory(c)} className={category === c ? 'category active-category' : 'category'}>{c}</button>)}</div></div>
        {error && <div className="inline-error"><span>{error}</span><button onClick={() => setError('')} aria-label="Dismiss"><X size={16}/></button></div>}
        {loading ? <div className="loading-state"><span className="loader"/> Finding good things…</div> : visibleEvents.length ? <div className="event-grid">{visibleEvents.map((event, i) => <EventCard key={event.id} event={event} index={i} onBook={() => { setTickets(1); setSelected(event) }} isAdmin={user?.role === 'admin'} onEdit={() => setAdminOpen(event)} onDelete={() => adminAction(`/events/${event.id}`, 'DELETE')} onSeats={() => { const count = Number(window.prompt('How many seats should be added?')); if (count > 0) adminAction(`/events/${event.id}/add-seats`, 'POST', { seats: count }) }}/>)}</div> : <div className="empty-state"><span>◌</span><h3>{searching ? 'No plans found just yet.' : 'That category is taking a breather.'}</h3><p>Try another search or browse all the good stuff.</p><button className="button button-outline" onClick={() => { setQuery(''); setSearching(false); chooseCategory('All events') }}>Show all events</button></div>}
        <div className="section-bottom"><span>MADE FOR THE MOMENTS THAT STICK.</span><span>SCROLL LESS. GO OUT MORE. <ArrowRight size={13}/></span></div>
      </section>
      <section className="last-call"><div className="last-call-icon"><Ticket size={22}/></div><div><span className="eyebrow">YOUR NEXT STORY STARTS HERE</span><h2>Say yes to <em>going out.</em></h2></div><button className="button button-dark" onClick={() => window.scrollTo({ top: document.getElementById('events')?.offsetTop, behavior: 'smooth' })}>Explore events <ArrowRight size={16}/></button></section>
    </main> : <main className="bookings-page"><div className="eyebrow muted-eyebrow">THE GOOD PART IS COMING</div><div className="section-heading"><div><h2>Your <em>tickets.</em></h2><p className="bookings-subtitle">All your plans, in one place.</p></div><button className="button button-outline" onClick={() => setView('discover')}><Compass size={16}/> Find something new</button></div>{error && <div className="inline-error">{error}</div>}{bookings.length ? <div className="booking-list">{bookings.map(b => <div className="booking-row" key={b.id}><div className={`booking-art ${palettes[b.category] || 'concert'}`}>{art[b.category] || '✳'}</div><div className="booking-info"><span className="eyebrow muted-eyebrow">{b.category} · {dateParts(b.starts_at).full}</span><h3>{b.event_name}</h3><p><MapPin size={14}/> {b.venue} <span className="dot-separator">·</span> {b.tickets} {b.tickets === 1 ? 'ticket' : 'tickets'}</p></div><div className="booking-total"><b>{money(b.total)}</b><span className={`status-pill ${b.status}`}>{b.status}</span></div>{b.status === 'confirmed' && new Date(b.starts_at) > new Date() && <button className="cancel-link" onClick={() => cancelBooking(b.id)}>Cancel</button>}</div>)}</div> : <div className="empty-state"><span>✳</span><h3>Your next favourite memory is out there.</h3><p>Book a ticket and it’ll find its way here.</p><button className="button button-dark" onClick={() => setView('discover')}>Browse events <ArrowRight size={16}/></button></div>}</main>}

    <footer className="footer"><a className="brand footer-brand" href="#top"><span className="brand-mark"><Sparkles size={16}/></span><span>afterhours<span className="brand-period">.</span></span></a><span>GOOD PLANS. GREAT STORIES.</span><span>BUILT WITH CARE BY CHIRAG KRIPLANI <span className="footer-heart">♥</span></span></footer>

    {notice && <div className="toast"><span className="toast-check"><Check size={14}/></span>{notice}<button onClick={() => setNotice('')}><X size={14}/></button></div>}
    {selected && <div className="modal-backdrop" onClick={() => setSelected(null)}><div className="modal booking-modal" onClick={e => e.stopPropagation()}><button className="modal-close" onClick={() => setSelected(null)}><X size={18}/></button><div className={`modal-art ${palettes[selected.category] || 'concert'}`}><span>{art[selected.category] || '✳'}</span><div className="modal-date"><b>{dateParts(selected.starts_at).day}</b><small>{dateParts(selected.starts_at).month}</small></div></div><span className="eyebrow muted-eyebrow">{selected.category} · {dateParts(selected.starts_at).full}</span><h2>{selected.name}</h2><p className="modal-location"><MapPin size={15}/> {selected.venue} <span>·</span> <Clock3 size={14}/> {dateParts(selected.starts_at).time}</p><p className="modal-description">{selected.description}</p><div className="ticket-picker"><div><b>Tickets</b><small>{selected.seats} spots left</small></div><div className="stepper"><button disabled={tickets <= 1} onClick={() => setTickets(tickets - 1)}><Minus size={15}/></button><b>{tickets}</b><button disabled={tickets >= selected.seats} onClick={() => setTickets(tickets + 1)}><Plus size={15}/></button></div></div><div className="modal-total"><span>Total</span><b>{money(selected.price * tickets)}</b></div><button className="button button-dark modal-submit" onClick={confirmBooking}>Confirm {tickets === 1 ? 'ticket' : `${tickets} tickets`} <ArrowRight size={16}/></button><p className="secure-note">A good plan, officially in your calendar.</p></div></div>}
    {authOpen && <div className="modal-backdrop" onClick={() => setAuthOpen(false)}><div className="modal auth-modal" onClick={e => e.stopPropagation()}><button className="modal-close" onClick={() => setAuthOpen(false)}><X size={18}/></button><div className="auth-mark"><Sparkles/></div><span className="eyebrow muted-eyebrow">{authMode === 'login' ? 'WELCOME BACK' : 'YOUR NEXT STORY STARTS HERE'}</span><h2>{authMode === 'login' ? 'Good to see you.' : 'Let’s make plans.'}</h2><p>{authMode === 'login' ? 'Your next great night is just a sign-in away.' : 'Create an account and find your next favourite thing.'}</p>{error && <div className="form-error">{error}</div>}<form onSubmit={submitAuth} className="auth-form">{authMode === 'register' && <label>Your name<input required name="name" minLength="2" placeholder="How should we call you?"/></label>}<label>Email address<input required type="email" name="email" placeholder="you@example.com"/></label><label>Password<input required type="password" name="password" minLength="8" placeholder="At least 8 characters"/></label><button className="button button-dark modal-submit">{authMode === 'login' ? 'Log in' : 'Create account'} <ArrowRight size={16}/></button></form><div className="auth-switch">{authMode === 'login' ? 'New around here?' : 'Already have an account?'} <button onClick={() => { setError(''); setAuthMode(authMode === 'login' ? 'register' : 'login') }}>{authMode === 'login' ? 'Create an account' : 'Log in'}</button></div></div></div>}
    {adminOpen && user?.role === 'admin' && <div className="modal-backdrop" onClick={() => setAdminOpen(false)}><div className="modal admin-modal" onClick={e => e.stopPropagation()}><button className="modal-close" onClick={() => setAdminOpen(false)}><X size={18}/></button><span className="eyebrow muted-eyebrow">THE HOUSEKEEPING</span><h2>{adminOpen === true ? 'Add an event.' : 'Edit this event.'}</h2><p>Give people something good to look forward to.</p><form className="admin-form" onSubmit={e => saveEvent(e, adminOpen === true ? null : adminOpen)}><label>Event name<input required name="name" defaultValue={adminOpen === true ? '' : adminOpen.name} placeholder="A night to remember"/></label><div className="form-two"><label>Event code<input required name="code" defaultValue={adminOpen === true ? '' : adminOpen.code} placeholder="MUM-005"/></label><label>Category<select name="category" defaultValue={adminOpen === true ? 'Concert' : adminOpen.category}>{['Concert','Conference','Sports','Theatre'].map(x => <option key={x}>{x}</option>)}</select></label></div><label>Venue<input required name="venue" defaultValue={adminOpen === true ? '' : adminOpen.venue} placeholder="Where it’s happening"/></label><div className="form-two"><label>Date & time<input required type="datetime-local" name="starts_at" defaultValue={adminOpen === true ? '' : new Date(adminOpen.starts_at).toISOString().slice(0,16)}/></label><label>Ticket price (₹)<input required min="0" type="number" name="price" defaultValue={adminOpen === true ? '' : adminOpen.price}/></label></div><div className="form-two"><label>Seats available<input required min="0" type="number" name="seats" defaultValue={adminOpen === true ? '' : adminOpen.seats}/></label><label>Image URL <small>(optional)</small><input name="image" defaultValue={adminOpen === true ? '' : adminOpen.image} placeholder="https://…"/></label></div><label>Short description<textarea name="description" rows="3" defaultValue={adminOpen === true ? '' : adminOpen.description} placeholder="What makes this one special?"/></label><button className="button button-dark modal-submit">{adminOpen === true ? 'Add event' : 'Save changes'} <ArrowRight size={16}/></button></form></div></div>}
  </div>
}

function EventCard({ event, index, onBook, isAdmin, onEdit, onDelete, onSeats }) {
  const date = dateParts(event.starts_at)
  const disabled = new Date(event.starts_at) <= new Date() || event.seats < 1
  return <article className={`event-card ${index === 0 ? 'featured-card' : ''}`}><div className={`event-art ${palettes[event.category] || 'concert'}`}><div className="art-noise"/><span className="art-glyph">{art[event.category] || '✳'}</span><div className="art-lines"/><div className="date-tile"><b>{date.day}</b><small>{date.month}</small></div><span className="art-category">{event.category}</span>{index === 0 && <span className="pick-badge"><Sparkles size={11}/> THE ONE TO CATCH</span>}</div><div className="event-card-body"><div className="event-meta"><span><CalendarDays size={13}/>{date.full}</span><span><Clock3 size={13}/>{date.time}</span></div><h3>{event.name}</h3><p className="event-venue"><MapPin size={14}/>{event.venue}</p>{event.description && <p className="event-description">{event.description}</p>}<div className="event-card-bottom"><div className="price-block"><b>{money(event.price)}</b><small> / person</small></div><div className="seat-label">{event.seats < 1 ? 'SOLD OUT' : `${event.seats} left`}</div></div><div className="card-actions"><button className="button button-dark book-button" disabled={disabled} onClick={onBook}>{event.seats < 1 ? 'Sold out' : 'Get tickets'} <ArrowRight size={15}/></button>{isAdmin && <div className="admin-card-actions"><button onClick={onEdit}>Edit</button><button onClick={onSeats}>+ Seats</button><button onClick={onDelete}>Delete</button></div>}</div></div></article>
}

import { fireEvent, render, screen } from '@testing-library/react'
import { Avatar } from '@/components/ui/Avatar'
import { graphemes, greetingName, initialsOf, normalizeName, shortName } from '@/lib/name'

const FAMILY = '\u{1F468}\u200D\u{1F469}\u200D\u{1F467}'

describe('name helpers', () => {
  it.each([
    ['𝙎𝙝𝙖𝙢𝙨𝙝𝙤𝙙', 'S'], // styled math letters (surrogate pairs)
    ['𝓐𝓵𝓲 𝓥𝓪𝓵𝓲𝔂𝓮𝓿', 'AV'],
    ['Ｊｏｈｎ', 'J'], // full-width
    ['ali valiyev', 'AV'],
    ['🔥 Олег', 'О'],
    [`${FAMILY} 🇺🇿 bek`, 'B'],
    ['🔥🔥🔥', ''], // emoji-only → icon
    ['123 💪', ''],
    ['', ''],
    ['\u3164\u2800', ''], // invisible fillers
    ['\uFFFD', ''],
  ])('initials of %j → %j', (name, expected) => {
    const out = initialsOf(name)
    expect(out).toBe(expected)
    expect(out).not.toMatch(/[?\uFFFD]/u)
  })

  it('handles null/undefined and normalizes', () => {
    expect(initialsOf(null)).toBe('')
    expect(initialsOf(undefined)).toBe('')
    expect(normalizeName('  𝙎𝙝𝙖𝙢\u200B \u3164 Bek ')).toBe('Sham Bek')
    expect(greetingName('🔥🔥')).toBe('')
    expect(greetingName('𝙎𝙝𝙖𝙢')).toBe('Sham')
  })

  it('never splits grapheme clusters', () => {
    expect(graphemes(`${FAMILY}a`)).toEqual([FAMILY, 'a'])
    expect(shortName(FAMILY.repeat(3), 2)).toBe(`${FAMILY}…`)
    expect(shortName('𝙎𝙝𝙖𝙢𝙨𝙝𝙤𝙙', 3)).toBe('𝙎𝙝…')
    expect(shortName('Ali', 5)).toBe('Ali')
  })

  it('falls back to code points without Intl.Segmenter', async () => {
    const original = Intl.Segmenter
    vi.resetModules()
    Reflect.deleteProperty(Intl, 'Segmenter') // simulate an old WebView
    try {
      const m = await import('@/lib/name')
      expect(m.initialsOf('𝙎𝙝𝙖𝙢')).toBe('S')
      expect(m.shortName('𝙎𝙝𝙖𝙢', 2)).toBe('𝙎…')
    } finally {
      Object.defineProperty(Intl, 'Segmenter', {
        value: original,
        configurable: true,
        writable: true,
      })
    }
  })
})

describe('Avatar', () => {
  it('shows initials for styled names and the user icon when no letters remain', () => {
    const { rerender } = render(<Avatar name="𝙎𝙝𝙖𝙢𝙨𝙝𝙤𝙙" sources={[]} />)
    expect(screen.getByTestId('avatar')).toHaveTextContent('S')
    expect(screen.getByTestId('avatar').textContent).not.toMatch(/[?\uFFFD]/u)
    rerender(<Avatar name="🔥🔥" sources={[]} />)
    expect(screen.getByTestId('avatar-icon')).toBeInTheDocument()
    rerender(<Avatar name="" sources={[null, undefined]} />)
    expect(screen.getByTestId('avatar-icon')).toBeInTheDocument()
    expect(screen.queryByRole('img', { hidden: true })).toBeNull()
  })

  it('tries photo_url, then our endpoint, then keeps the initials', () => {
    const { container } = render(
      <Avatar
        name="Ali"
        sources={['https://t.me/i/userpic/320/x.jpg', '/api/v1/users/1/avatar?v=1']}
      />,
    )
    const img = () => container.querySelector('img') as HTMLImageElement
    expect(img()).toHaveAttribute('src', 'https://t.me/i/userpic/320/x.jpg')
    expect(img()).toHaveAttribute('loading', 'lazy')
    expect(img()).toHaveAttribute('width', '48')
    expect(img()).toHaveClass('opacity-0')
    fireEvent.error(img())
    expect(img()).toHaveAttribute('src', '/api/v1/users/1/avatar?v=1')
    fireEvent.load(img())
    expect(img()).toHaveClass('opacity-100')
    fireEvent.error(img())
    expect(container.querySelector('img')).toBeNull()
    expect(screen.getByTestId('avatar')).toHaveTextContent('A')
  })
})

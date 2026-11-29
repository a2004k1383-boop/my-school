/** Persian-first formatting for numbers and academic dates (Asia/Tehran). */

const PERSIAN_DIGITS = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹']
const SCHOOL_TIME_ZONE = 'Asia/Tehran'
const EMPTY = '—'

const numberFormats = new Map<number, Intl.NumberFormat>()

function numberFormat(digits: number): Intl.NumberFormat {
  let formatter = numberFormats.get(digits)
  if (formatter === undefined) {
    formatter = new Intl.NumberFormat('fa-IR', { maximumFractionDigits: digits })
    numberFormats.set(digits, formatter)
  }
  return formatter
}

const dateTimeFormat = new Intl.DateTimeFormat('fa-IR', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: SCHOOL_TIME_ZONE,
})

const dateFormat = new Intl.DateTimeFormat('fa-IR', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  timeZone: SCHOOL_TIME_ZONE,
})

/** Convert Latin digits to Persian digits, e.g. «08:00» → «۰۸:۰۰». */
export function faDigits(value: string | number): string {
  return String(value).replace(/\d/g, (digit) => PERSIAN_DIGITS[Number(digit)] ?? digit)
}

/** Format a number with Persian digits; `null` renders as a dash. */
export function faNumber(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return EMPTY
  }
  return numberFormat(digits).format(value)
}

/** Format an ISO instant the way the school shows it. */
export function faDateTime(iso: string | null | undefined): string {
  if (!iso) {
    return EMPTY
  }
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? EMPTY : dateTimeFormat.format(date)
}

/** Today's date in the school timezone, e.g. «شنبه ۷ آذر». */
export function faToday(): string {
  return dateFormat.format(new Date())
}

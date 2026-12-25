// Preview and test links (?r=home&lang=ar&seed=check …) open the sample record in a set state.
// They must never touch a real person's data: in preview mode nothing is saved to this phone,
// and a release build (VITE_RELEASE=1) ignores these links completely.
export const RELEASE = import.meta.env.VITE_RELEASE === '1'

const KEYS = ['r', 'demo', 'seed', 'acct', 'expired', 'otp', 'rec', 'hosp', 'offline', 'ai', 'sheet', 'lang', 'size', 'bold', 'digits', 'person', 'theme']

/** The preview options in the address, or none in a release build. */
export const previewQuery = new URLSearchParams(RELEASE ? '' : location.search)

/** True when this page was opened from a preview link: show it, but save nothing. */
export const PREVIEW = KEYS.some((k) => previewQuery.has(k))

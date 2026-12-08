# Design spec: Editorial

## Colors

Use the warm paper and green palette from Direction A. Contrast ratios use WCAG relative luminance for opaque colors. Text pairs meet 4.5:1 and control outlines meet 3:1 against the listed backgrounds.

| Token | Hex | Job | Contrast |
|---|---|---|---|
| `--bg` | #F6F2E9 | Warm paper background | — |
| `--surface` | #FFFDF8 | Fields and secondary buttons | — |
| `--text` | #292B25 | Body, headings, and labels | 12.82:1 on `--bg`, 14.09:1 on `--surface` |
| `--muted` | #5C594F | Hints, placeholders, and disabled labels | 6.27:1 on `--bg`, 6.89:1 on `--surface` |
| `--speaker` | #465F50 | Model speaker label | 6.24:1 on `--bg` |
| `--accent` | #30594A | Primary button fill and secondary button text | 7.79:1 on `--surface` |
| `--accent-hover` | #244537 | Primary button hover fill | — |
| `--on-accent` | #FFFFFF | Primary button text | 7.91:1 on `--accent`, 10.60:1 on `--accent-hover` |
| `--divider` | #C9C0AF | Decorative rules between transcript rows | — |
| `--control-border` | #776F60 | Field and button outlines | 4.45:1 on `--bg`, 4.89:1 on `--surface`, 4.24:1 on `--correct-bg`, 4.26:1 on `--error-bg` (non-text) |
| `--focus` | #447E65 | Keyboard focus outline | 4.25:1 on `--bg`, 4.68:1 on `--surface` (non-text) |
| `--correct-bg` | #E4F0E7 | Correct answer and feedback background | — |
| `--correct-text` | #205B3C | Correct answer and feedback text | 6.83:1 on `--correct-bg` |
| `--error-bg` | #FAEAE8 | Error and incorrect answer background | — |
| `--error-text` | #891D2C | Error and incorrect answer text | 7.91:1 on `--error-bg` |

## Type

Use `system-ui, -apple-system, "Segoe UI", sans-serif` for controls and interface text. Use `Georgia, "Times New Roman", serif` for the brand, page title, transcript, and quiz question headings. Interface body text is 16px with 1.55 line height. Transcript text is 20px with 1.48 line height. Use 14px for labels, 22px for section headings, and a fluid page title from 43px to 77px.

| Font-size token | Value | Use |
|---|---|---|
| `--font-size-small` | `0.875rem` | Field labels, speaker labels, and quiz progress |
| `--font-size-body` | `1rem` | Interface body text |
| `--font-size-transcript` | `1.25rem` | Transcript text |
| `--font-size-section` | `1.375rem` | Section headings |
| `--font-size-title` | `clamp(2.6875rem, 8vw, 4.8125rem)` | Fluid page title |

## Spacing and shape

Use 4, 8, 12, 16, 24, 32, and 48px spacing. Center chat and quiz content in a column up to 46rem wide. Keep messages in chronological order, separated by thin rules, with a 4.5rem speaker column on wider screens. Use `--radius: 3px` for fields, buttons, and feedback boxes.

## Components and states

- **Messages.** Use the paper background and serif text for both roles. Label each row explicitly as “You” or “Model.” Render the user label in bold with `--text` and the model label with `--speaker`. Messages are static and have no hover, focus, or disabled state.
- **Buttons.** Primary buttons use `--on-accent` on `--accent`, switching to `--accent-hover` on hover. Secondary buttons use `--accent` text on `--surface` with a solid `--control-border` and underline their text on hover. Keyboard focus uses a 3px `--focus` outline with a 3px offset. Disabled buttons use `--muted` text on `--surface`, a dashed `--control-border`, and a `not-allowed` cursor.
- **Message input and model picker.** Use `--surface`, `--text`, and `--control-border`. Darken the border to `--text` on hover and use the shared focus outline. Disabled fields use `--muted` text on `--surface`, a dashed `--control-border`, and a `not-allowed` cursor. Give the textarea placeholder opaque `--muted` text and keep field labels visible.
- **Errors.** Show plain-language errors in `--error-text` on `--error-bg` and announce them to assistive technology. The message is static. A retry action follows the button rules.
- **Quiz.** Place **Generate a quiz** in a simple action row below the transcript and above the composer. Use the same centered column for the separate quiz view. Show progress, one question, four answer buttons, and a return action. Use secondary buttons before selection. After selection, label the correct answer in words and show it in `--correct-text` on `--correct-bg`. Use `--error-text` on `--error-bg` for an incorrect selection. Both states keep the control border. Lock all answers, announce the explanation, and move focus predictably through the quiz and back to chat.

## Phone width

At 600px and below, reduce the main padding to 16px, wrap the header controls, and let headings wrap. At 460px and below, place each speaker label above its message. Keep quiz choices stacked with comfortable tap targets and allow long messages and answers to wrap without sideways scrolling.

import type { Language } from '../i18n/translations'

type LanguageSelectorProps = {
  language: Language
  onChange: (language: Language) => void
  label: string
}

function LanguageSelector({
  language,
  onChange,
  label,
}: LanguageSelectorProps) {
  return (
    <div className="language-selector">
      <span className="language-label">{label}</span>

      <div
        className="language-options"
        role="group"
        aria-label={label}
      >
        <button
          type="button"
          className={`language-option ${language === 'pt-BR' ? 'is-active' : ''}`}
          aria-pressed={language === 'pt-BR'}
          onClick={() => onChange('pt-BR')}
        >
          PT-BR
        </button>

        <button
          type="button"
          className={`language-option ${language === 'en' ? 'is-active' : ''}`}
          aria-pressed={language === 'en'}
          onClick={() => onChange('en')}
        >
          EN
        </button>
      </div>
    </div>
  )
}

export default LanguageSelector
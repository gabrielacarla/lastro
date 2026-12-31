import { useEffect, useState } from 'react'
import './App.css'
import LanguageSelector from './components/LanguageSelector'
import { translations, type Language } from './i18n/translations'

interface FindingSummary {
  id: string
  finding_type: string
  status: string
  title: string
  description: string
  first_detected_at: string
  last_detected_at: string
  resolved_at: string | null
  dismissed_at: string | null
  recurrence_of_id: string | null
}

interface FindingsResponse {
  items: FindingSummary[]
  total: number
  limit: number
  offset: number
}

function App() {
  const [language, setLanguage] = useState<Language>('pt-BR')
  const [findings, setFindings] = useState<FindingSummary[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [hasError, setHasError] = useState(false)

  const t = translations[language]

  useEffect(() => {
    document.documentElement.lang = language
  }, [language])

  useEffect(() => {
    const controller = new AbortController()

    async function loadFindings() {
      try {
        setIsLoading(true)
        setHasError(false)

        const response = await fetch('/findings', {
          signal: controller.signal,
        })

        if (!response.ok) {
          throw new Error('Failed to load findings')
        }

        const data: FindingsResponse = await response.json()

        setFindings(data.items)
      } catch (error) {
        if (error instanceof Error && error.name === 'AbortError') {
          return
        }

        setHasError(true)
      } finally {
        if (!controller.signal.aborted) {
          setIsLoading(false)
        }
      }
    }

    loadFindings()

    return () => controller.abort()
  }, [])

  const steps = [
    t.source,
    t.observation,
    t.comparison,
    t.decision,
  ]

  return (
    <main className="system-shell">
      <header className="system-header">
        <div className="header-main">
          <a className="wordmark" href="/" aria-label="Lastro">
            LASTRO
          </a>

          <LanguageSelector
            language={language}
            onChange={setLanguage}
            label={t.language}
          />
        </div>

        <div className="header-context">
          <span>{t.systemName}</span>
          <span className="header-separator">|</span>
          <span>{t.version}</span>
        </div>
      </header>

      <section
        className="workflow-section"
        aria-label={t.investigationFlow}
      >
        <div className="section-heading">
          <span>01</span>
          <span className="heading-separator">|</span>
          <span>{t.investigationFlow}</span>
        </div>

        <div className="workflow">
          {steps.map((step, index) => (
            <div className="workflow-item" key={step}>
              <span className="step-index">
                0{index + 1}
              </span>
              <span className="step-name">{step}</span>
              {index < steps.length - 1 && (
                <span className="workflow-arrow" aria-hidden="true">
                  →
                </span>
              )}
            </div>
          ))}
        </div>
      </section>

      <section className="investigation-section">
        <div className="section-heading">
          <span>02</span>
          <span className="heading-separator">|</span>
          <h1>{t.findings}</h1>
        </div>

        <div className="investigation-panel">
          {isLoading ? (
            <div className="empty-state">
              <span className="empty-state-marker" aria-hidden="true">
                [ .. ]
              </span>
              <p>{t.loadingFindings}</p>
            </div>
          ) : hasError ? (
            <div className="empty-state">
              <span className="empty-state-marker" aria-hidden="true">
                [ !! ]
              </span>
              <p>{t.findingsLoadError}</p>
            </div>
          ) : findings.length === 0 ? (
            <div className="empty-state">
              <span className="empty-state-marker" aria-hidden="true">
                [ 00 ]
              </span>
              <p>{t.workspaceDescription}</p>
            </div>
          ) : (
            <div className="finding-list">
              {findings.map((finding) => (
                <article className="finding-item" key={finding.id}>
                  <h2>{finding.title}</h2>
                  <p>{finding.description}</p>
                </article>
              ))}
            </div>
          )}
        </div>
      </section>

      <footer className="system-footer">
        <span>LASTRO</span>
        <span className="footer-separator">|</span>
        <span>© 2026</span>
      </footer>
    </main>
  )
}

export default App
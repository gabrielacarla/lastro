export type Language = 'pt-BR' | 'en'

export const translations = {
  'pt-BR': {
    language: 'Idioma',
    systemName: 'Sistema de Investigação',
    version: 'Versão 0.1',
    investigationFlow: 'Fluxo de Investigação',
    source: 'Origem',
    observation: 'Observação',
    comparison: 'Comparação',
    decision: 'Decisão',
    findings: 'Ocorrências',
    loadingFindings: 'Carregando ocorrências...',
    findingsLoadError: 'Não foi possível carregar as ocorrências.',
    workspaceDescription: 'Nenhuma ocorrência registrada.',
  },
  en: {
    language: 'Language',
    systemName: 'Investigation System',
    version: 'Version 0.1',
    investigationFlow: 'Investigation Flow',
    source: 'Source',
    observation: 'Observation',
    comparison: 'Comparison',
    decision: 'Decision',
    findings: 'Findings',
    loadingFindings: 'Loading findings...',
    findingsLoadError: 'Unable to load findings.',
    workspaceDescription: 'No findings registered.',
  },
} as const
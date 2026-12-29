/** Starter suggestions per career field. Users can also add their own. */
const FIELDS: Record<string, { companies: string[]; jobTitles: string[]; topics: string[] }> = {
  'Software': {
    companies: ['Google', 'Microsoft', 'Amazon', 'Apple', 'Meta', 'Shopify', 'Atlassian', 'Salesforce', 'Adobe', 'Oracle', 'IBM', 'SAP'],
    jobTitles: ['Software engineer', 'Frontend developer', 'Backend developer', 'Full stack developer', 'DevOps engineer', 'Mobile developer', 'QA engineer', 'Engineering manager'],
    topics: ['Cloud', 'DevOps', 'Web development', 'Mobile development', 'Cybersecurity', 'Open source', 'AI', 'System design'],
  },
  'Data and AI': {
    companies: ['Google', 'Microsoft', 'Amazon', 'NVIDIA', 'OpenAI', 'Anthropic', 'Databricks', 'Snowflake', 'Meta', 'IBM', 'Cohere', 'Palantir'],
    jobTitles: ['Data analyst', 'Data scientist', 'Data engineer', 'Machine learning engineer', 'AI engineer', 'Business intelligence analyst', 'Research scientist'],
    topics: ['Machine learning', 'Generative AI', 'Data engineering', 'Analytics', 'MLOps', 'Computer vision', 'Cloud'],
  },
  'Fintech': {
    companies: ['Stripe', 'PayPal', 'Visa', 'Mastercard', 'Wise', 'Revolut', 'Block', 'Wealthsimple', 'Scotiabank', 'RBC', 'TD', 'Adyen'],
    jobTitles: ['Data analyst', 'Product manager', 'Software engineer', 'Risk analyst', 'Compliance analyst', 'Business analyst'],
    topics: ['Payments', 'Open banking', 'Blockchain', 'Fraud and risk', 'Regulation', 'AI', 'Cybersecurity'],
  },
  'Finance and banking': {
    companies: ['JPMorgan Chase', 'Goldman Sachs', 'Morgan Stanley', 'HSBC', 'Citi', 'RBC', 'TD', 'Scotiabank', 'BMO', 'CIBC', 'BlackRock', 'Barclays'],
    jobTitles: ['Financial analyst', 'Investment banking analyst', 'Accountant', 'Risk analyst', 'Portfolio manager', 'Auditor'],
    topics: ['Investment banking', 'Capital markets', 'Wealth management', 'Accounting', 'Risk management', 'Private equity'],
  },
  'Consulting': {
    companies: ['McKinsey', 'Boston Consulting Group', 'Bain', 'Deloitte', 'PwC', 'EY', 'KPMG', 'Accenture', 'Capgemini'],
    jobTitles: ['Consultant', 'Business analyst', 'Strategy analyst', 'Project manager'],
    topics: ['Strategy', 'Digital transformation', 'Operations', 'Change management', 'Sustainability'],
  },
  'Marketing': {
    companies: ['Google', 'Meta', 'HubSpot', 'Salesforce', 'Unilever', 'Procter & Gamble', 'WPP', 'Publicis', 'TikTok'],
    jobTitles: ['Marketing coordinator', 'Digital marketer', 'Content strategist', 'Brand manager', 'SEO specialist', 'Social media manager'],
    topics: ['Digital marketing', 'Content', 'SEO', 'Social media', 'Branding', 'Growth', 'Marketing analytics'],
  },
  'Product and design': {
    companies: ['Google', 'Apple', 'Microsoft', 'Figma', 'Adobe', 'Airbnb', 'Spotify', 'Shopify', 'Canva'],
    jobTitles: ['Product manager', 'Product designer', 'UX designer', 'UI designer', 'UX researcher', 'Graphic designer'],
    topics: ['Product management', 'UX research', 'UI design', 'Design systems', 'Accessibility', 'Growth'],
  },
  'Healthcare': {
    companies: ['Johnson & Johnson', 'Pfizer', 'Roche', 'Novartis', 'Siemens Healthineers', 'Medtronic', 'AstraZeneca', 'Sanofi'],
    jobTitles: ['Nurse', 'Research associate', 'Clinical research coordinator', 'Health data analyst', 'Pharmacist', 'Healthcare administrator'],
    topics: ['Health tech', 'Clinical research', 'Public health', 'Biotech', 'Medical devices', 'Digital health'],
  },
};

export const CAREER_FIELDS = Object.keys(FIELDS);

function suggest(kind: 'companies' | 'jobTitles' | 'topics', careerField: string) {
  const all = [...new Set(Object.values(FIELDS).flatMap((f) => f[kind]))].sort();
  return { popular: FIELDS[careerField]?.[kind] ?? [], all };
}

export const companySuggestions = (careerField: string) => suggest('companies', careerField);
export const jobTitleSuggestions = (careerField: string) => suggest('jobTitles', careerField);
export const topicSuggestions = (careerField: string) => suggest('topics', careerField);

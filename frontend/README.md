# Smart Contract KPI Optimizer - Frontend

A React + TypeScript single-page application that demonstrates the full RAG workflow for construction contract analysis and smart contract generation.

## Setup

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
```

## Features

- **4-Step Wizard Interface**:
  1. Project Situation - Select KPIs and contract
  2. Impactful Clauses - View ranked clauses by KPI impact
  3. Standards Comparison - Compare project clauses with FIDIC standards
  4. Smart Contracts - View generated Solidity code and KPI improvements

- **Mock Backend**: All API calls are mocked with realistic sample data
- **TypeScript**: Fully typed for type safety
- **Tailwind CSS**: Modern, responsive UI with utility classes

## Project Structure

```
src/
  ├── App.tsx                    # Main app component with state management
  ├── main.tsx                   # Entry point
  ├── types.ts                   # TypeScript type definitions
  ├── api/
  │   └── mockBackend.ts        # Mock API functions
  └── components/
      ├── Layout.tsx             # Layout wrapper
      ├── KpiSelectorStep.tsx   # Step 1: KPI selection
      ├── ClauseRankingStep.tsx # Step 2: Clause ranking table
      ├── StandardsComparisonStep.tsx # Step 3: Standards comparison
      └── SmartContractStep.tsx # Step 4: Smart contract generation
```

## Tech Stack

- React 18
- TypeScript
- Vite
- Tailwind CSS









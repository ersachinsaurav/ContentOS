# Contributing to ContentOS

Thank you for considering contributing to ContentOS.

## Code of Conduct

Be respectful and constructive in all interactions.

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- Ollama
- Git

### Fork and Clone

```bash
git clone https://github.com/YOUR_USERNAME/ContentOS.git
cd ContentOS
git remote add upstream https://github.com/ersachinsaurav/ContentOS.git
cp .env.example .env
```

## Development Setup

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install pytest pytest-asyncio black isort flake8
uvicorn app.main:app --reload --port 5221
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Tests

```bash
cd backend && pytest
cd frontend && npm test
```

## Making Changes

### Branch Naming

- `feature/add-twitter-threads`
- `fix/ollama-connection-timeout`
- `docs/update-api-examples`
- `refactor/simplify-orchestrator`

### Commit Messages

```
type(scope): description

feat(api): add support for Instagram Reels
fix(ollama): handle connection timeout
docs(readme): add troubleshooting section
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

## Pull Request Process

1. Update your fork:
   ```bash
   git fetch upstream
   git checkout main
   git merge upstream/main
   ```

2. Create feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. Push and create PR

### PR Checklist

- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tests pass

## Style Guidelines

### Python

- PEP 8
- Type hints
- Max line length: 100
- Use `black` and `isort`

```bash
black app/
isort app/
flake8 app/
```

### JavaScript/React

- Functional components with hooks
- Meaningful variable names
- CSS variables for theming

## Reporting Bugs

Include:
- Bug description
- Steps to reproduce
- Expected behavior
- Environment (OS, Python, Node versions)

## Key Principles

1. Backend controls all AI decisions
2. Models are infrastructure
3. Stable API contract
4. Memory efficiency
5. Local first - no cloud dependencies

## Questions?

Open an issue with the `question` label.

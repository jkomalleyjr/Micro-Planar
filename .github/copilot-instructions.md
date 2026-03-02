# Copilot Instructions for Micro-Planar

## Repository Overview

Micro-Planar is a software project managed by jkomalleyjr. This repository uses GitHub Copilot coding agents to assist with development tasks.

## Project Structure

This is a new repository. The structure will evolve as the project develops.

```
.
├── .github/
│   └── copilot-instructions.md   # Copilot agent instructions
└── LICENSE                        # MIT License
```

## Development Commands

As this is a new repository, development commands will be added as the project structure is defined.

### Placeholder Commands
- Build: To be determined
- Test: To be determined
- Lint: To be determined

## Code Style Guidelines

### General Principles
- Write clean, readable, and maintainable code
- Follow consistent naming conventions
- Add comments for complex logic
- Keep functions small and focused
- Use meaningful variable and function names

### Best Practices
- Prefer composition over inheritance
- Write self-documenting code
- Include error handling
- Validate inputs
- Follow language-specific best practices

## Git Workflow

### Branch Strategy
- Main branch: `main` (or `master`)
- Feature branches: `feature/<description>`
- Bug fix branches: `fix/<description>`
- Copilot branches: `copilot/<task-description>`

### Commit Message Format
Use conventional commits format:
```
<type>(<scope>): <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

### Example Commits
```
feat(api): add user authentication endpoint

Implement JWT-based authentication for API users.

Closes #123
```

```
docs: update README with installation instructions
```

## Agent Boundaries and Guidelines

### What Copilot CAN Do
- Write and modify source code
- Create and update tests
- Update documentation
- Fix bugs and implement features
- Refactor code for better quality
- Add comments and improve code readability

### What Copilot SHOULD NOT Do
- Never commit secrets, API keys, or sensitive credentials
- Do not delete or modify the LICENSE file
- Do not make breaking changes without clear justification
- Avoid making changes outside the scope of assigned issues
- Do not modify CI/CD configurations without explicit instruction
- Never introduce security vulnerabilities

### Security Guidelines
- Always validate and sanitize user inputs
- Use parameterized queries for database operations
- Follow principle of least privilege
- Keep dependencies up to date
- Use secure coding practices for the language/framework in use

## Review Process

All Copilot-generated code should be:
1. Reviewed for correctness and quality
2. Tested to ensure it works as expected
3. Checked for security vulnerabilities
4. Validated against the original requirements

## Additional Notes

- This is a living document and will be updated as the project evolves
- Refer to language-specific style guides as they are adopted
- Consult project maintainers for architecture decisions
- When in doubt, ask for clarification before making significant changes

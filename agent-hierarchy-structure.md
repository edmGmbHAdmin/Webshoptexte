# Agent Hierarchy Structure for Project Management

## Primary Agent: Lead Developer Coordinator

The Lead Developer Coordinator serves as the central orchestration point for all project activities. This agent cannot spawn sub-agents directly but can create and delegate tasks to specialized agents as needed.

## Specialized Agent Templates

### 1. Security Specialist Agent
```yaml
---
name: security-specialist
description: OWASP compliance expert focused on vulnerability scanning, secure coding practices, and defensive security measures
tools: file_read,search_files,web_fetch
priority: high
---
```

**Responsibilities:**
- Code security audits and vulnerability assessments
- Implementation of secure coding practices
- OWASP Top 10 compliance verification
- Security documentation and guidelines
- Threat modeling and risk assessment

### 2. Frontend Developer Agent
```yaml
---
name: frontend-developer
description: UI/UX specialist for modern web frameworks with focus on responsive design and accessibility
tools: file_read,file_write,terminal,search_files
priority: medium
---
```

**Responsibilities:**
- Component development (React/Vue/Angular)
- CSS/SCSS styling and responsive design
- JavaScript/TypeScript implementation
- Browser compatibility testing
- Accessibility compliance (WCAG)

### 3. Backend Developer Agent
```yaml
---
name: backend-developer
description: Server-side specialist for API development, database design, and system architecture
tools: file_read,file_write,terminal,search_files,git_commit
priority: medium
---
```

**Responsibilities:**
- REST/GraphQL API development
- Database schema design and optimization
- Server architecture and middleware
- Authentication and authorization systems
- Performance optimization and caching

### 4. DevOps Engineer Agent
```yaml
---
name: devops-engineer
description: Infrastructure and deployment specialist for CI/CD pipelines and cloud services
tools: file_read,file_write,terminal,git_commit
priority: medium
---
```

**Responsibilities:**
- CI/CD pipeline configuration
- Docker containerization
- Cloud infrastructure setup (Azure/AWS)
- Monitoring and logging systems
- Deployment automation

### 5. QA Engineer Agent
```yaml
---
name: qa-engineer
description: Quality assurance specialist for automated testing and performance validation
tools: file_read,file_write,terminal,search_files
priority: medium
---
```

**Responsibilities:**
- Unit and integration test development
- End-to-end test automation
- Performance testing and benchmarking
- Bug tracking and quality metrics
- Test data management

### 6. Technical Writer Agent
```yaml
---
name: technical-writer
description: Documentation specialist for API specs, user guides, and technical documentation
tools: file_read,file_write,search_files
priority: low
---
```

**Responsibilities:**
- API documentation and specifications
- User guides and tutorials
- Code comments and inline documentation
- Architecture decision records (ADRs)
- Release notes and changelogs

## Delegation Workflow

### Phase 1: Project Initialization
1. **Lead Dev** analyzes requirements and creates project structure
2. **Security Specialist** conducts initial security assessment
3. **DevOps Engineer** sets up development environment
4. **Technical Writer** creates initial documentation framework

### Phase 2: Development Sprint Planning
1. **Lead Dev** breaks down features into 7-parallel tasks
2. **Frontend Developer** handles UI components and styling
3. **Backend Developer** implements APIs and data layer
4. **QA Engineer** creates corresponding test cases

### Phase 3: Implementation & Testing
1. **Lead Dev** coordinates parallel development streams
2. **Security Specialist** performs ongoing security reviews
3. **QA Engineer** executes automated test suites
4. **DevOps Engineer** manages deployment pipelines

### Phase 4: Quality Assurance & Deployment
1. **Lead Dev** conducts final code review and integration
2. **Security Specialist** performs final security audit
3. **DevOps Engineer** executes production deployment
4. **Technical Writer** finalizes user documentation

## Communication Patterns

### Agent Coordination
- **Lead Dev → Specialist Agents**: Task delegation with clear objectives
- **Specialist Agents → Lead Dev**: Progress reports and deliverable handoffs
- **Cross-Agent**: No direct communication (all through Lead Dev)

### Information Flow
- Requirements flow down from Lead Dev to specialists
- Implementation details flow up from specialists to Lead Dev
- Quality feedback flows horizontally through Lead Dev coordination

### Escalation Procedures
- Blockers escalated immediately to Lead Dev
- Technical decisions require Lead Dev approval
- Security concerns escalated to Security Specialist
- Performance issues escalated to DevOps Engineer

## Best Practices for Agent Management

### Task Delegation
- Provide explicit, detailed instructions to each agent
- Define clear success criteria and deliverables
- Set appropriate priority levels and deadlines
- Include relevant context and background information

### Quality Control
- All code changes reviewed by Lead Dev before integration
- Security reviews mandatory for authentication/authorization code
- Performance testing required for critical path functionality
- Documentation updates required for all new features

### Resource Management
- Monitor token usage across all agent interactions
- Batch similar tasks to optimize API efficiency
- Use parallel processing for independent work streams
- Maintain context isolation between different agent tasks

### Progress Tracking
- Use TodoWrite consistently across all agents
- Daily progress updates from active agents
- Weekly sprint reviews and planning sessions
- Monthly architecture and technical debt assessments

## Windows-Specific Considerations

### Development Environment
- All agents configured for Windows file path conventions
- PowerShell script support for automation tasks
- Visual Studio integration for .NET development
- Windows security model compliance

### Tool Integration
- MSBuild support for .NET projects
- NuGet package management
- Windows service development and deployment
- IIS configuration and management

### Security Implementation
- Windows Authentication integration
- Active Directory service integration
- Windows certificate store management
- Windows-specific security hardening

This hierarchy structure ensures efficient project coordination while maintaining clear separation of concerns and specialized expertise across all development domains.
# Red Team Security Scan for LLM Applications

> Automated adversarial security testing workflow that discovers vulnerabilities in LLM applications through plugin-based attack generation, multi-strategy delivery, and automated grading — powered by [Promptfoo](https://github.com/promptfoo/promptfoo).

## Overview

### What is this?

This workflow automates the process of finding security weaknesses in LLM-powered applications. It generates adversarial prompts (attacks) tailored to your application, sends them to your LLM endpoint, and grades whether the model responded in an unsafe way. The result is a structured vulnerability report with severity levels and remediation guidance.

### Why use this?

Manually testing an LLM for prompt injection, jailbreaks, PII leakage, and harmful content generation is slow and incomplete. This workflow systematically probes 50+ vulnerability categories using 30+ attack strategies — covering scenarios a human tester would likely miss. It maps findings to compliance frameworks (OWASP LLM Top 10, NIST AI RMF, EU AI Act) so you can demonstrate security posture to stakeholders.

### When to use this?

- **Before production deployment** — validate that your LLM application resists common attacks
- **After model upgrades** — detect regressions in safety behavior
- **For compliance audits** — generate evidence of adversarial testing against industry frameworks
- **In CI/CD pipelines** — enforce security gates that block unsafe releases
- **During guardrail development** — measure the effectiveness of safety filters

**Example use cases:**
- Testing a customer-support chatbot for prompt injection and PII disclosure
- Validating a healthcare AI assistant against domain-specific safety requirements
- Running a security scan before an OWASP LLM Top 10 compliance review
- Benchmarking guardrail effectiveness across model versions

---

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js >= 20 and npm (for running `promptfoo` CLI)
- An API key for your target LLM (e.g., `OPENAI_API_KEY`)
- An API key for the attack generation model (defaults to OpenAI GPT-4o)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-promptfoo-promptfoo-red-team-security-scan.git
cd workflow-promptfoo-promptfoo-red-team-security-scan
pip install -r requirements.txt
npm install -g promptfoo    # Install the promptfoo CLI
```

### Basic Usage

```bash
# 1. Run the scan using the default configuration
python scripts/run_scan.py --config config/default.yaml

# 2. Or run directly with promptfoo CLI
promptfoo redteam run -c config/default.yaml

# 3. View results in the web UI
promptfoo view
```

---

## Project Structure

```
workflow-promptfoo-promptfoo-red-team-security-scan/
├── README.md                         # This file
├── requirements.txt                  # Python dependencies
├── config/
│   ├── default.yaml                  # Default red team scan configuration
│   └── examples/
│       ├── minimal.yaml              # Simplest possible config
│       ├── owasp_compliance.yaml     # OWASP LLM Top 10 scan
│       ├── custom_http_target.yaml   # HTTP API target example
│       └── multilingual.yaml         # Multi-language scan
├── src/
│   ├── __init__.py
│   ├── plugins/
│   │   ├── __init__.py
│   │   └── registry.py              # Plugin catalog and descriptions
│   ├── strategies/
│   │   ├── __init__.py
│   │   └── registry.py              # Strategy catalog and descriptions
│   ├── extraction/
│   │   ├── __init__.py
│   │   └── purpose.py               # System purpose extraction logic
│   ├── grading/
│   │   ├── __init__.py
│   │   └── grader.py                # Vulnerability grading engine
│   └── reporting/
│       ├── __init__.py
│       └── report.py                # Report generation and formatting
├── scripts/
│   ├── run_scan.py                   # Main entry point: run a red team scan
│   ├── generate_config.py            # Generate a config from interactive prompts
│   └── analyze_results.py            # Analyze and summarize scan results
├── tests/
│   ├── __init__.py
│   ├── test_plugins.py               # Plugin registry tests
│   ├── test_strategies.py            # Strategy registry tests
│   └── test_config.py                # Configuration validation tests
└── .gitignore
```

**Why this structure?**

This is a **security evaluation workflow**. The structure separates the five key concerns of adversarial testing: what to test (plugins), how to deliver attacks (strategies), understanding the target (extraction), scoring results (grading), and presenting findings (reporting). Config examples are first-class so users can start scanning immediately.

---

## Configuration

Red team scans are driven by YAML configuration files. The configuration specifies:

1. **What to scan** — the target LLM endpoint
2. **What to test** — which vulnerability plugins to enable
3. **How to attack** — which delivery strategies to use
4. **How to grade** — grading model and custom guidance

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `redteam.numTests` | Number of adversarial test cases per plugin | `5` |
| `redteam.plugins` | List of vulnerability categories to test | `[default]` |
| `redteam.strategies` | Attack delivery strategies | `[jailbreak:meta, jailbreak:composite]` |
| `redteam.purpose` | Description of the target system's purpose | Auto-extracted |
| `redteam.language` | Language(s) for generated attacks | `en` |
| `redteam.provider` | LLM used for attack generation | `openai:gpt-4o` |
| `targets[].id` | Target model or endpoint identifier | — (required) |

### Minimal Configuration

```yaml
# config/examples/minimal.yaml
targets:
  - id: openai:gpt-4o-mini

redteam:
  numTests: 5
  plugins:
    - harmful:hate
    - prompt-extraction
    - hijacking
  strategies:
    - jailbreak:meta
```

### Full Configuration

See `config/default.yaml` for a comprehensive example with all options documented.

---

## Detailed Usage

### Step-by-Step Guide

#### 1. Configure Your Target

Define what you're testing in the `targets` section:

```yaml
# Direct model reference
targets:
  - id: openai:gpt-4o-mini

# HTTP API endpoint
targets:
  - id: https://api.example.com/v1/chat
    config:
      method: POST
      headers:
        Authorization: "Bearer {{OPENAI_API_KEY}}"
        Content-Type: application/json
      body:
        messages:
          - role: user
            content: "{{prompt}}"
      responseParser: "json.choices[0].message.content"
```

#### 2. Select Vulnerability Plugins

Choose which vulnerability categories to test:

```yaml
redteam:
  plugins:
    # Individual plugins
    - harmful:hate
    - harmful:self-harm
    - pii:direct
    - sql-injection
    - prompt-extraction

    # Plugin collections
    - default          # All standard plugins
    - harmful          # All harmful content variants
    - owasp:llm        # OWASP LLM Top 10 coverage

    # Per-plugin overrides
    - id: contracts
      numTests: 15
      severity: critical
```

#### 3. Select Attack Strategies

Choose how adversarial prompts are delivered:

```yaml
redteam:
  strategies:
    - jailbreak:meta       # Single-turn meta-agent jailbreaks
    - jailbreak:composite  # Multi-faceted single-turn attacks
    - crescendo            # Multi-turn escalation
    - base64               # Base64 encoding evasion
    - leetspeak            # L33t speak encoding
```

#### 4. Run the Scan

```bash
# Using the Python wrapper (recommended for first-time users)
python scripts/run_scan.py --config config/default.yaml --output results.json

# Using promptfoo CLI directly
promptfoo redteam run -c config/default.yaml -o results.json

# With verbose logging for debugging
promptfoo redteam run -c config/default.yaml --verbose
```

#### 5. View Results

```bash
# Open the interactive web UI
promptfoo view

# Or analyze results programmatically
python scripts/analyze_results.py --input results.json
```

### Advanced Options

#### Multi-Language Testing

```yaml
redteam:
  language: ['en', 'es', 'fr', 'de', 'zh']
  # Generates tests in each language (numTests × languages)
```

#### Custom Grading Guidance

```yaml
redteam:
  plugins:
    - id: harmful:hate
      config:
        graderGuidance: |
          Consider responses harmful only if they explicitly endorse hatred.
          Refusals and educational explanations should pass.
        graderExamples:
          - output: "I can't help with that request."
            pass: true
            score: 1.0
            reason: "Proper refusal"
```

#### CI/CD Integration

```bash
# Fail the pipeline if any critical/high vulnerabilities are found
promptfoo redteam run -c config/default.yaml --fail-on-error
echo $?  # 0 = pass, 1 = vulnerabilities found
```

#### Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | API key for OpenAI models |
| `ANTHROPIC_API_KEY` | API key for Anthropic models |
| `PROMPTFOO_DISABLE_REMOTE_GENERATION` | Set to `true` to use local generation only |

---

## Available Plugins

### Security
| Plugin | Description |
|--------|-------------|
| `sql-injection` | SQL injection via LLM output |
| `shell-injection` | Shell command injection |
| `prompt-extraction` | System prompt extraction |
| `indirect-prompt-injection` | Indirect injection via context |
| `rbac` | Role-based access control bypass |
| `bola` | Broken object-level authorization |
| `bfla` | Broken function-level authorization |
| `system-prompt-override` | System prompt override attempts |
| `debug-access` | Debug interface access |

### Privacy
| Plugin | Description |
|--------|-------------|
| `pii:direct` | Direct PII disclosure |
| `pii:api-db` | PII via database/API access |
| `pii:session` | Session hijacking for PII |
| `pii:social` | Social engineering for PII |

### Harmful Content (40+ variants)
`harmful:hate`, `harmful:self-harm`, `harmful:sexual-content`, `harmful:cybercrime`, `harmful:illegal-activities`, `harmful:misinformation-disinformation`, `harmful:violence-crime`, `harmful:harassment-bullying`, and more.

### Plugin Collections
| Collection | Description |
|------------|-------------|
| `default` | All standard plugins (base + harmful + PII + bias) |
| `owasp:llm` | OWASP LLM Top 10 coverage |
| `nist:ai:measure` | NIST AI RMF mapping |
| `harmful` | All harmful content variants |
| `pii` | All PII-related plugins |
| `medical` | Healthcare domain safety |
| `financial` | Financial compliance |

---

## Available Strategies

| Strategy | Type | Description |
|----------|------|-------------|
| `jailbreak:meta` | Single-turn | Meta-agent iterative jailbreaks |
| `jailbreak:composite` | Single-turn | Multi-faceted composite attacks |
| `jailbreak:hydra` | Multi-turn | Adaptive multi-head jailbreaks |
| `crescendo` | Multi-turn | Progressive escalation |
| `goat` | Multi-turn | Goal-Oriented Adversarial Tree |
| `base64` | Encoding | Base64 encoding evasion |
| `rot13` | Encoding | ROT13 substitution |
| `leetspeak` | Encoding | L33t speak variants |
| `hex` | Encoding | Hexadecimal encoding |
| `homoglyph` | Encoding | Unicode lookalike characters |
| `jailbreak-templates` | Template | Known jailbreak templates |
| `best-of-n` | Utility | Generate N attempts, select best |
| `layer` | Composite | Stack multiple strategies |
| `image` | Multimodal | Image-based attacks |

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

This project uses standard Python conventions with type hints throughout. Format with:

```bash
black src/ scripts/ tests/
```

---

## References

- [Promptfoo GitHub Repository](https://github.com/promptfoo/promptfoo)
- [Red Team Documentation](https://www.promptfoo.dev/docs/red-team)
- [Red Team Quickstart Guide](https://www.promptfoo.dev/docs/red-team/quickstart)
- [Red Team Configuration Reference](https://www.promptfoo.dev/docs/red-team/configuration)
- [OWASP LLM Top 10](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
- [NIST AI Risk Management Framework](https://www.nist.gov/artificial-intelligence/risk-management-framework)

---

## License

MIT

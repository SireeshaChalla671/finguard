import sys
from pathlib import Path

import pytest

# Ensure workspace root is in sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))


@pytest.fixture
def threat_model_text():
    tm_path = root_dir / "docs" / "threat_model.md"
    assert tm_path.exists(), "docs/threat_model.md does not exist"
    return tm_path.read_text(encoding="utf-8")


@pytest.fixture
def limitations_text():
    lim_path = root_dir / "docs" / "limitations.md"
    assert lim_path.exists(), "docs/limitations.md does not exist"
    return lim_path.read_text(encoding="utf-8")


def test_threat_model_exists():
    """1. Verify docs/threat_model.md exists."""
    tm_path = root_dir / "docs" / "threat_model.md"
    assert tm_path.exists()


def test_limitations_exists():
    """2. Verify docs/limitations.md exists."""
    lim_path = root_dir / "docs" / "limitations.md"
    assert lim_path.exists()


def test_threat_model_contains_attacker_model(threat_model_text):
    """3. Verify threat model contains attacker model section."""
    assert "Attacker Model" in threat_model_text
    assert "Manipulated Tool Arguments" in threat_model_text or "tool arguments" in threat_model_text.lower()


def test_threat_model_contains_trusted_components(threat_model_text):
    """4. Verify threat model contains trusted components section/table."""
    assert "Trusted Components" in threat_model_text
    assert "AI Agent" in threat_model_text
    assert "Untrusted" in threat_model_text


def test_threat_model_contains_security_assumptions(threat_model_text):
    """5. Verify threat model contains security assumptions section."""
    assert "Security Assumptions" in threat_model_text


def test_threat_model_contains_out_of_scope_threats(threat_model_text):
    """6. Verify threat model contains out-of-scope threats section."""
    assert "Out-of-Scope Threats" in threat_model_text or "Out of Scope" in threat_model_text


def test_threat_model_contains_attack_to_control_mapping(threat_model_text):
    """7. Verify threat model contains attack-to-control mapping."""
    assert "Attack-to-Control Mapping" in threat_model_text or "Primary Security Control" in threat_model_text


def test_limitations_contains_benchmark_limitations(limitations_text):
    """8. Verify limitations document contains benchmark limitations."""
    assert "Limited Benchmark Size" in limitations_text or "34 deterministic scenarios" in limitations_text


def test_limitations_contains_performance_limitations(limitations_text):
    """9. Verify limitations document contains performance benchmark limitations."""
    assert "Performance Benchmark" in limitations_text or "latency" in limitations_text.lower()


def test_limitations_contains_authentication_limitations(limitations_text):
    """10. Verify limitations document contains authentication prototype limitations."""
    assert "Authentication Prototype" in limitations_text or "Header-Based" in limitations_text or "headers" in limitations_text.lower()


def test_documentation_does_not_claim_universal_security(threat_model_text, limitations_text):
    """11. Verify documentation does not make un-qualified claims of universal security."""
    combined = threat_model_text + "\n" + limitations_text
    # Check that blanket unscientific claims are NOT present as un-qualified statements
    assert "FinGuard provides 100% security." not in combined
    assert "FinGuard eliminates all financial AI risks." not in combined
    assert "FinGuard is production-ready." not in combined

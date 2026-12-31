#!/usr/bin/env python3
"""
Render Capability-Based Microservices in Lateralus: Composing secure, pipeline-driven network services with capability-aware stage boundaries in the canonical Lateralus paper style (A4, Helvetica/Courier).
"""
from pathlib import Path

from _lateralus_template import render_paper

OUT = Path(__file__).resolve().parents[1] / 'pdf' / 'lateralus-capability-microservices.pdf'

TITLE = 'Capability-Based Microservices in Lateralus'
SUBTITLE = 'Composing secure, pipeline-driven network services with capability-aware stage boundaries'
META = 'bad-antics · April 2026 · Lateralus Language Research'

ABSTRACT = """Capability-based security is a strong fit for microservices, especially when service interactions are structured as pipelines. Lateralus brings capability-aware stage boundaries and pipeline configuration to service composition.

This paper describes how to model secure service workflows, enforce capability contracts, and publish pipeline manifests for distributed microservices.

The result is a service architecture where both dataflow and authority are explicit and reviewable."""

SECTIONS = [
    ('1. Pipeline-Driven Microservices', [
        'Microservices are often designed as independent stages in a larger workflow. Lateralus naturally maps service interactions to pipeline stages, preserving the flow of data and authority.',
        'This paper explores how capability-based access control and pipeline semantics combine to produce secure distributed services.',
        'The result is a service architecture where both the dataflow and the security model are explicit and reviewable.',
        'We explain why a capability-aware pipeline model reduces the risk of privilege escalation and unintended authority leakage in service compositions.',
    ]),
    ('2. Capability Contracts at Stage Boundaries', [
        'Each microservice stage declares the capabilities it requires and the capabilities it relinquishes. Lateralus encodes these declarations in the pipeline manifest.',
        'The compiler verifies that the composed workflow does not grant excessive authority and that service boundaries are respected.',
        'Capability contracts specify the resource and network privileges needed by each stage, making authority explicit in the published artifact.',
        'This section defines the contract language and the validation rules for capability-safe composition.',
    ]),
    ('3. Secure Service Composition', [
        'Service composition becomes secure when the pipeline semantics and capability constraints are both explicit. Lateralus allows pipeline authors to compose services while preserving least authority.',
        'The compiler can enforce that sensitive data flows only through authorized stages and that services cannot access capabilities outside their contract.',
        'This approach reduces the attack surface of distributed systems by limiting each stage to the minimal capabilities it needs.',
        'Through compile-time verification and runtime isolation, Lateralus microservices achieve robust security without sacrificing modularity or developer velocity.',
    ]),
]

if __name__ == '__main__':
    render_paper(
        out_path=str(OUT),
        title=TITLE,
        subtitle=SUBTITLE,
        meta=META,
        abstract=ABSTRACT,
        sections=SECTIONS,
    )
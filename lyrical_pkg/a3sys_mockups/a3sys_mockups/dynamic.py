# ===========================================================================================
# ASLab - Autonomous Systems Laboratory, Universidad Politecnica de Madrid (UPM)
# Project : AIRSHIP (Horizon Europe GA 101096487), tasks T7.2 and T7.3
# System  : A3Sys v3 - mockups of the configuration generator and verifier (any application)
# Baseline: A3Sys OpsCon v3.0 (5.3 b, P-3; AD-15, AD-16; IF-17, IF-18)
#           SysML A3SysArchitecture::Mockups::MockConfigurationGenerator,
#           MockConfigurationVerifier
# Copyright (c) 2026 Universidad Politecnica de Madrid. BSD-3-Clause license.
# ===========================================================================================
"""Mockups of an external configuration generator and of a run-time configuration verifier.

They implement the same interfaces as the built-in generator and future plugins
(a3sys.core.dynamic), so that the handling of dynamic assemblies by A3Sys (hard constraints,
verdicts, Table 10, console) can be developed and tested on A3Sys-M before any real generator or
verifier exists. Both are deterministic: scripted from the scenario, no randomness.

MockConfigurationGenerator returns scripted assemblies for a function, including ones that
deliberately violate a hard constraint (a flight-critical component, a component inside the
FCS, an unavailable dependency). MockConfigurationVerifier returns the verdict scripted for an
assembly, or a default verdict; an optional projection callback stands for the craft model, and
a simulated latency above the time budget makes the verdict INCONCLUSIVE (time-out).
"""
import fnmatch
from typing import Callable, Dict, List, Optional, Sequence

from a3sys.core.dynamic import (INCONCLUSIVE, PASSED, ConfigurationGenerator, ConfigurationVerifier,
                                DynamicAssembly, GenerationRequest, VerificationEvidence,
                                VerificationRequest, assembly_id, make_assembly)


class MockConfigurationGenerator(ConfigurationGenerator):
    """Scripted assemblies, by function.

    script: {function: [{'design': name, 'requires': [components], 'quality': q,
                         'switches': component (optional), 'why': text (optional)}, ...]}
    """

    method = 'MOCK'

    def __init__(self, script: Optional[Dict[str, Sequence[dict]]] = None, simulated_latency_s: float = 0.0):
        self.script = dict(script or {})
        self.simulated_latency_s = simulated_latency_s
        self.requests: List[GenerationRequest] = []

    def generate(self, request: GenerationRequest) -> List[DynamicAssembly]:
        self.requests.append(request)
        if self.simulated_latency_s > request.time_budget_s:
            return []                              # nothing within the budget
        out = []
        for offset, item in enumerate(self.script.get(request.function, [])[:request.max_candidates]):
            out.append(make_assembly(
                request, assembly_id(request.first_id + offset, request.function), item['design'],
                list(item.get('requires', [])), item.get('base', ''), float(item.get('quality', 0.5)),
                [item.get('why', 'scripted by the scenario (mock generator)')], self.method,
                component=item.get('switches', '')))
        return out


class MockConfigurationVerifier(ConfigurationVerifier):
    """Scripted verdicts by assembly id or design name (glob patterns), else default_verdict.

    project: optional callback(request) -> (verdict, summary) standing for the craft kinematic
    and energy model (projectWithCraftModel); it is consulted before the default verdict.
    """

    method = 'MOCK'

    def __init__(self, default_verdict: str = PASSED, scripted: Optional[Dict[str, str]] = None,
                 simulated_latency_s: float = 0.0,
                 project: Optional[Callable[[VerificationRequest], Optional[tuple]]] = None):
        self.default_verdict = default_verdict
        self.scripted = dict(scripted or {})
        self.simulated_latency_s = simulated_latency_s
        self.project = project
        self.requests: List[VerificationRequest] = []

    def verify(self, request: VerificationRequest) -> VerificationEvidence:
        self.requests.append(request)
        a = request.assembly
        verdict, summary = None, ''
        for pattern, scripted in self.scripted.items():
            if fnmatch.fnmatch(a.id, pattern) or fnmatch.fnmatch(a.design, pattern):
                verdict, summary = scripted, f'scripted verdict for {pattern}'
                break
        if verdict is None and self.project is not None:
            projected = self.project(request)
            if projected:
                verdict, summary = projected
        if verdict is None:
            verdict, summary = self.default_verdict, 'default verdict of the mock verifier'
        if self.simulated_latency_s > request.time_budget_s:
            verdict = INCONCLUSIVE                      # bounded() reports the time-out as well
        return VerificationEvidence(method=self.method, verdict=verdict,
                                    confidence=0.5 if verdict == INCONCLUSIVE else 0.9,
                                    horizon_s=request.horizon_s, duration_s=self.simulated_latency_s,
                                    summary=summary)

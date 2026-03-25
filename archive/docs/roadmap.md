# Roadmap

---

## v0.1 — Current

- [x] DMFL: YAML schema, full Decision Unit field set
- [x] DMFS: Core specification — resolution algorithm, `VerdictRecord`, conformance levels, invariants
- [x] DMFT: `dmf-validate`, `dmf-resolve`, `dmf-lineage`, `dmf-audit`, `dmf-diff` — interface contracts
- [x] DMFR: Specification — Decision Objects, runtime profiles, Query API
- [x] Three worked examples: compressor shutdown, grid reconfiguration, reactor pressure relief
- [x] Repository scaffold: MkDocs site, CODEOWNERS, CI workflows, PR template

---

## v0.2

- [ ] **DMFL-EL**: Formal expression language specification — deterministic, runtime-agnostic grammar
- [ ] **DMFL**: JSON representation alongside YAML
- [ ] **DMFL**: Decision Unit test fixture format — define input scenarios, assert expected verdicts
- [ ] **DMFS**: Normative `VerdictEvent` envelope with transport bindings (MQTT, Kafka, CloudEvents)
- [ ] **DMFT**: `dmf-test` — formal test suite runner
- [ ] **DMFT**: `dmf-author` — guided authoring wizard with industrial templates
- [ ] **DMFR**: Reference runtime implementation (cloud profile, open-source)
- [ ] **DMFL + DMFS**: Open-source release (Apache 2.0)

---

## v0.3

- [ ] **DMFR**: Edge profile reference implementation (embedded / ONNX target)
- [ ] **DMFT**: `dmf-registry` client — publish, version, subscribe to Decision Unit definitions
- [ ] **DMFT**: `dmf-sign` — cryptographic signing for tamper-evident DU deployment
- [ ] **DMFS**: Federated Decision Graph specification — edge-cloud boundary crossing
- [ ] Model registry integration: MLflow, Vertex AI, IBM Watson Model Registry

---

## v1.0

- [ ] DMFL and DMFS stability commitment: no breaking changes without major version
- [ ] Full conformance test suite published
- [ ] `dmf-migrate` — version migration for deployed Decision Objects
- [ ] DMFT enterprise features: advanced audit, SIEM integration, decision health dashboards
- [ ] Community governance: DEP process, RFC process, CLA infrastructure
- [ ] Industry working group engagement: IEC TC65, NAMUR, OPC Foundation

---

## Open questions

These are tracked as DEP candidates. Discussion welcome via [GitHub Issues](https://github.com/your-org/dmf/issues).

| Question | Status |
|---|---|
| Expression language: adopt CEL, JSONata, or DMF-native? | Open — DEP planned |
| Escalation queue transport: standardize on MQTT/Kafka topic schema or leave runtime-defined? | Open |
| Lineage graph storage: W3C PROV or DMF-native provenance schema? | Open |
| Open-source governance: Apache 2.0 + CLA, or MIT? | Decided: Apache 2.0 + CLA (pending release) |

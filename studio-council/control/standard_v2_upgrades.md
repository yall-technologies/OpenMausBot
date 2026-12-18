# Standard v2 upgrades

`standard_v1.md` is not edited. Each upgrade names the test that proves it.

| Id | Upgrade | Test |
| --- | --- | --- |
| U-1 | Everyone who should look, looks | `tests/test_authority.py::AuthorityTest.test_u1_missing_signature_blocks` |
| U-2 | Objections are tests, not opinions | `tests/test_authority.py::AuthorityTest.test_u2_objection_needs_a_check` |
| U-3 | Plan B is written before the build starts | `tests/test_authority.py::AuthorityTest.test_u3_plan_b_before_cannot_build` |
| U-4 | Andy fixes technical plan problems himself | `tests/test_authority.py::AuthorityTest.test_u4_andy_logs_technical_changes` |
| U-5 | A contract for every step, and a brief for every role | `tests/test_authority.py::AuthorityTest.test_u5_step_contract` |
| U-6 | One failure ladder | `tests/test_authority.py::AuthorityTest.test_u6_failure_ladder` |
| U-7 | Ready to build is a bar, not a feeling | `tests/test_authority.py::AuthorityTest.test_u7_ready_bar` |
| U-8 | Every failure becomes a step next time | `tests/test_authority.py::AuthorityTest.test_u8_failure_becomes_a_step` |
| U-9 | Forecasts from measured times | `tests/test_authority.py::AuthorityTest.test_u9_forecast_stays_an_estimate` |
| U-10 | One inbox, and one short card of business questions | `tests/test_authority.py::AuthorityTest.test_u10_one_card_and_no_repeat` |
| U-11 | The mini app contract and the code caps | `tests/test_authority.py::AuthorityTest.test_u11_line_cap` |
| U-12 | Guards are re-tested every week | `tests/test_authority.py::AuthorityTest.test_u12_guards_rerun` |
| U-13 | What Andy knows about you is yours | `tests/test_authority.py::AuthorityTest.test_u13_export_bundle` |
| U-14 | A scoreboard for the first 20 builds | `tests/test_authority.py::AuthorityTest.test_u14_scoreboard` |

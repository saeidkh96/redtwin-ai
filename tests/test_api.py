from redtwin.api import app


def test_api_exposes_v1_contract_routes() -> None:
    paths = {route.path for route in app.routes}
    assert "/health" in paths
    assert "/v1/twin/state" in paths
    assert "/v1/scenarios/run" in paths
    assert "/v1/capabilities" in paths


def test_scenario_targets_each_machine_and_records_matching_events(monkeypatch) -> None:
    from redtwin import api

    monkeypatch.setattr(api, "runtime", api.TwinRuntime())
    monkeypatch.setattr(api, "events", api.EventStore())
    assert 'id="machine"' in api.dashboard()
    api.tick(api.TickRequest())
    for selected in api.runtime.factory.machines:
        before = api.state()["machines"]
        result = api.run_scenario(api.ScenarioRequest(name="vibration_spike", machine_id=selected.id))
        assert result["target_machine"] == selected.id
        assert api.get_events()["events"][-1]["data"] == result
        assert api.get_insights()["insights"][0]["machine_id"] == selected.id
        for old, new in zip(before, result["state"]["machines"], strict=True):
            if new["id"] == selected.id:
                assert new["status"] == "degraded"
            else:
                assert old == new
        api.run_scenario(api.ScenarioRequest(name="recovery", machine_id=selected.id))
        assert selected.status == "idle"
        assert not api.get_insights()["insights"]

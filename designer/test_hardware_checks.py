import unittest

from hardware_checks import assess, template, STAGES


def complete():
    report = template()
    report["environment"] = {k: "example" for k in report["environment"]}
    for stage in report["stages"].values():
        stage["tft_sha256"] = "a" * 64
        for check in stage["checks"].values():
            check["result"] = "pass"
    return report


class HardwareChecksTests(unittest.TestCase):
    def test_blank_is_never_pass(self):
        result = assess(template())
        self.assertFalse(result["all_required_checks_recorded_pass"])
        self.assertEqual(result["stages"]["A"], "incomplete")
        self.assertEqual(result["stages"]["B"], "blocked_by_previous_stage")
        self.assertFalse(result["hardware_verified_by_tool"])

    def test_order_and_failure(self):
        r = complete()
        r["stages"]["B"]["checks"]["boot"] = {"result": "fail", "note": "No display"}
        result = assess(r)
        self.assertEqual(result["stages"]["A"], "recorded_pass")
        self.assertEqual(result["stages"]["B"], "failed")
        self.assertEqual(result["stages"]["F"], "blocked_by_previous_stage")
        self.assertFalse(result["all_required_checks_recorded_pass"])

    def test_missing_hash_and_environment(self):
        r = complete()
        r["stages"]["C"]["tft_sha256"] = ""
        self.assertEqual(assess(r)["stages"]["C"], "incomplete")
        r = complete()
        r["environment"]["homey_version"] = ""
        self.assertFalse(assess(r)["all_required_checks_recorded_pass"])

    def test_recorded_pass_not_hardware_certification(self):
        r = complete()
        r["timings_ms"]["A"]["navigation"] = [100, 120, 140]
        result = assess(r)
        self.assertTrue(result["all_required_checks_recorded_pass"])
        self.assertFalse(result["hardware_verified_by_tool"])
        self.assertEqual(result["timings"]["A"]["navigation"]["median_ms"], 120)

    def test_no_silent_skip_or_invalid_measurement(self):
        r = complete()
        r["stages"]["F"]["checks"]["enum_choice"]["result"] = "not_applicable"
        with self.assertRaises(ValueError):
            assess(r)
        r = complete()
        r["timings_ms"]["A"]["navigation"] = [True]
        with self.assertRaises(ValueError):
            assess(r)
        r = complete()
        r["stages"]["A"]["checks"]["climate"] = {"result": "not_applicable", "note": "No test thermostat"}
        self.assertTrue(assess(r)["all_required_checks_recorded_pass"])


if __name__ == "__main__":
    unittest.main()

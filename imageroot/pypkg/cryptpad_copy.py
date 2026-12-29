#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import os
import agent


def configure(env):
    """Configure a clone, a moved or a restored instance with the settings of its source."""
    # A never configured instance stays so: no service starts and no route is added
    if not env.get("TRAEFIK_HOST"):
        return
    result = agent.tasks.run(agent_id=os.environ["AGENT_ID"], action="configure-module", data={
        "host": env["TRAEFIK_HOST"],
        "sandbox_host": env["SANDBOX_HOST"],
        # The DNS may not point to this node yet: the admin turns it on again
        "lets_encrypt": False,
        "user_domain": env["USER_DOMAIN"],
        "access_group": env.get("ACCESS_GROUP", ""),
        "office": env.get("CRYPTPAD_OFFICE") == "yes",
        "guest_creation": env.get("CRYPTPAD_GUEST_CREATION") == "yes",
        "guest_access": env.get("CRYPTPAD_GUEST_ACCESS") == "yes",
        "otp": env.get("DEX_OTP") == "yes",
        "cryptpad_password": env.get("CRYPTPAD_PASSWORD") == "yes",
        "local_accounts": env.get("CRYPTPAD_LOCAL_ACCOUNTS") == "yes",
        "admin_keys": env.get("ADMIN_KEYS", "").split(),
    })
    agent.assert_exp(result["exit_code"] == 0, "The configure-module subtask failed!")

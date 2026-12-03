<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("security.title") }}</h2>
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getConfiguration">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-configuration')"
          :description="error.getConfiguration"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row v-if="isNotConfigured">
      <cv-column>
        <NsInlineNotification
          kind="info"
          :title="$t('security.not_configured_title')"
          :description="$t('security.not_configured_description')"
          :actionLabel="$t('security.go_to_settings')"
          @action="goToAppPage(instanceName, 'settings')"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <h4 class="mg-bottom-sm">{{ $t("security.otp_title") }}</h4>
          <p class="section-description">
            {{ $t("security.otp_description") }}
          </p>
          <cv-form @submit.prevent="configureModule('otp')">
            <NsToggle
              value="otp"
              :label="$t('security.otp')"
              v-model="isOtpEnabled"
              :disabled="isFormDisabled"
              class="mg-bottom"
            >
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsInlineNotification
              v-if="error.configureModule && savingBlock === 'otp'"
              kind="error"
              :title="$t('action.configure-module')"
              :description="error.configureModule"
              :showCloseButton="false"
              class="maxwidth"
            />
            <NsButton
              kind="primary"
              :icon="Save20"
              :loading="loading.configureModule && savingBlock === 'otp'"
              :disabled="isFormDisabled"
              >{{ $t("settings.save") }}</NsButton
            >
          </cv-form>
        </cv-tile>
      </cv-column>
    </cv-row>
    <!-- separate form: resetting a code must not save the settings -->
    <cv-row v-if="config.otp">
      <cv-column>
        <cv-tile light>
          <h4 class="mg-bottom-sm">{{ $t("security.reset_otp") }}</h4>
          <p class="section-description">
            {{ $t("security.reset_otp_description") }}
          </p>
          <cv-form @submit.prevent="resetOtp">
            <NsTextInput
              :label="$t('security.reset_otp_user')"
              v-model.trim="resetOtpUser"
              class="mg-bottom maxwidth"
              :invalid-message="$t(error.user)"
              :disabled="loading.resetOtp"
              ref="user"
            />
            <NsInlineNotification
              v-if="error.resetOtp"
              kind="error"
              :title="$t('action.reset-otp')"
              :description="error.resetOtp"
              :showCloseButton="false"
              class="maxwidth"
            />
            <NsButton
              kind="secondary"
              :icon="Reset20"
              :loading="loading.resetOtp"
              :disabled="loading.resetOtp"
              >{{ $t("security.reset_otp_button") }}</NsButton
            >
          </cv-form>
        </cv-tile>
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <h4 class="mg-bottom-sm">{{ $t("security.accounts_title") }}</h4>
          <p class="section-description">
            {{ $t("security.accounts_description") }}
          </p>
          <cv-form @submit.prevent="configureModule('accounts')">
            <NsToggle
              value="cryptpad_password"
              :label="$t('security.cryptpad_password')"
              v-model="isCryptpadPasswordEnabled"
              :disabled="isFormDisabled"
              class="mg-bottom"
            >
              <template #tooltip>
                {{ $t("security.cryptpad_password_tooltip") }}
              </template>
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsInlineNotification
              v-if="isCryptpadPasswordEnabled"
              kind="warning"
              :title="$t('security.cryptpad_password_warning_title')"
              :description="
                $t('security.cryptpad_password_warning_description')
              "
              :showCloseButton="false"
              class="maxwidth"
            />
            <!-- once set, a CryptPad password cannot be removed: say it before turning the option off -->
            <NsInlineNotification
              v-if="config.cryptpad_password && !isCryptpadPasswordEnabled"
              kind="info"
              :title="$t('security.cryptpad_password_off_title')"
              :description="$t('security.cryptpad_password_off_description')"
              :showCloseButton="false"
              class="maxwidth"
            />
            <NsToggle
              value="local_accounts"
              :label="$t('security.local_accounts')"
              v-model="isLocalAccountsEnabled"
              :disabled="isFormDisabled"
              class="mg-bottom"
            >
              <template #tooltip>
                {{ $t("security.local_accounts_tooltip") }}
              </template>
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsInlineNotification
              v-if="isLocalAccountsEnabled"
              kind="warning"
              :title="$t('security.local_accounts_warning_title')"
              :description="$t('security.local_accounts_warning_description')"
              :showCloseButton="false"
              class="maxwidth"
            />
            <NsInlineNotification
              v-if="error.configureModule && savingBlock === 'accounts'"
              kind="error"
              :title="$t('action.configure-module')"
              :description="error.configureModule"
              :showCloseButton="false"
              class="maxwidth"
            />
            <NsButton
              kind="primary"
              :icon="Save20"
              :loading="loading.configureModule && savingBlock === 'accounts'"
              :disabled="isFormDisabled"
              >{{ $t("settings.save") }}</NsButton
            >
          </cv-form>
        </cv-tile>
      </cv-column>
    </cv-row>
  </cv-grid>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import {
  QueryParamService,
  UtilService,
  TaskService,
  IconService,
  PageTitleService,
} from "@nethserver/ns8-ui-lib";

export default {
  name: "Security",
  mixins: [
    TaskService,
    IconService,
    UtilService,
    QueryParamService,
    PageTitleService,
  ],
  pageTitle() {
    return this.$t("security.title") + " - " + this.appName;
  },
  data() {
    return {
      q: {
        page: "security",
      },
      urlCheckInterval: null,
      // the whole configuration, sent back with only the security fields changed
      config: {},
      isOtpEnabled: false,
      isCryptpadPasswordEnabled: false,
      isLocalAccountsEnabled: false,
      resetOtpUser: "",
      savingBlock: "",
      loading: {
        getConfiguration: false,
        configureModule: false,
        resetOtp: false,
      },
      error: {
        getConfiguration: "",
        configureModule: "",
        resetOtp: "",
        user: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    isNotConfigured() {
      return !this.loading.getConfiguration && this.config.host === "";
    },
    isFormDisabled() {
      return (
        this.loading.getConfiguration ||
        this.loading.configureModule ||
        !this.config.host
      );
    },
  },
  created() {
    this.getConfiguration();
  },
  beforeRouteEnter(to, from, next) {
    next((vm) => {
      vm.watchQueryData(vm);
      vm.urlCheckInterval = vm.initUrlBindingForApp(vm, vm.q.page);
    });
  },
  beforeRouteLeave(to, from, next) {
    clearInterval(this.urlCheckInterval);
    next();
  },
  methods: {
    async getConfiguration() {
      this.loading.getConfiguration = true;
      this.error.getConfiguration = "";
      const taskAction = "get-configuration";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.getConfigurationAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.getConfigurationCompleted
      );
      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.getConfiguration = this.getErrorMessage(err);
        this.loading.getConfiguration = false;
      }
    },
    getConfigurationAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.getConfiguration = this.$t("error.generic_error");
      this.loading.getConfiguration = false;
    },
    getConfigurationCompleted(taskContext, taskResult) {
      this.config = taskResult.output;
      this.isOtpEnabled = this.config.otp;
      this.isCryptpadPasswordEnabled = this.config.cryptpad_password;
      this.isLocalAccountsEnabled = this.config.local_accounts;
      this.loading.getConfiguration = false;
    },
    async configureModule(block) {
      this.savingBlock = block;
      this.error.configureModule = "";
      this.loading.configureModule = true;
      const taskAction = "configure-module";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.configureModuleAborted
      );
      this.core.$root.$once(
        `${taskAction}-validation-failed-${eventId}`,
        this.configureModuleValidationFailed
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.configureModuleCompleted
      );
      const c = this.config;
      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            host: c.host,
            sandbox_host: c.sandbox_host,
            lets_encrypt: c.lets_encrypt,
            user_domain: c.user_domain,
            access_group: c.access_group,
            office: c.office,
            guest_creation: c.guest_creation,
            guest_access: c.guest_access,
            admin_keys: c.admin_keys,
            otp: block === "otp" ? this.isOtpEnabled : c.otp,
            cryptpad_password:
              block === "accounts"
                ? this.isCryptpadPasswordEnabled
                : c.cryptpad_password,
            local_accounts:
              block === "accounts"
                ? this.isLocalAccountsEnabled
                : c.local_accounts,
          },
          extra: {
            title: this.$t("settings.instance_configuration", {
              instance: this.instanceName,
            }),
            description: this.$t("settings.configuring"),
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.configureModule = this.getErrorMessage(err);
        this.loading.configureModule = false;
      }
    },
    configureModuleAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.configureModule = this.$t("error.generic_error");
      this.loading.configureModule = false;
    },
    configureModuleValidationFailed(validationErrors) {
      // the other fields come from Settings: send the user there to fix them
      this.loading.configureModule = false;
      this.error.configureModule = validationErrors
        .map((e) => this.$t("settings." + e.error))
        .join(" ");
    },
    configureModuleCompleted() {
      this.loading.configureModule = false;
      this.getConfiguration();
    },
    async resetOtp() {
      this.error.resetOtp = "";
      this.error.user = "";
      if (!this.resetOtpUser) {
        this.error.user = "common.required";
        this.focusElement("user");
        return;
      }
      this.loading.resetOtp = true;
      const taskAction = "reset-otp";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.resetOtpAborted
      );
      this.core.$root.$once(
        `${taskAction}-validation-failed-${eventId}`,
        this.resetOtpValidationFailed
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.resetOtpCompleted
      );
      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: { user: this.resetOtpUser },
          extra: {
            title: this.$t("security.reset_otp_task", {
              user: this.resetOtpUser,
            }),
            eventId,
          },
        })
      );
      const err = res[0];
      if (err) {
        console.error(`error creating task ${taskAction}`, err);
        this.error.resetOtp = this.getErrorMessage(err);
        this.loading.resetOtp = false;
      }
    },
    resetOtpAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.resetOtp = this.$t("error.generic_error");
      this.loading.resetOtp = false;
    },
    resetOtpValidationFailed(validationErrors) {
      this.loading.resetOtp = false;
      const key = "security." + validationErrors[0].error;
      // schema errors such as an empty name have no message of their own
      this.error.user = this.$te(key) ? key : "error.generic_error";
      this.focusElement("user");
    },
    resetOtpCompleted() {
      this.loading.resetOtp = false;
      this.resetOtpUser = "";
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";
.mg-bottom {
  margin-bottom: $spacing-06;
}

.mg-bottom-sm {
  margin-bottom: $spacing-03;
}

.section-description {
  max-width: 38rem;
  margin-bottom: $spacing-06;
  color: $text-02;
}

.maxwidth {
  max-width: 38rem;
}
</style>

<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("settings.title") }}</h2>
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
    <cv-row v-if="isRouteMissing">
      <cv-column>
        <NsInlineNotification
          kind="warning"
          :title="$t('settings.no_route_title')"
          :description="$t('settings.no_route_description')"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-form @submit.prevent="configureModule">
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-sm">{{ $t("settings.web_access") }}</h4>
            <p class="section-description">
              {{ $t("settings.two_hosts_description") }}
            </p>
            <NsTextInput
              :label="$t('settings.host')"
              placeholder="cryptpad.example.org"
              v-model.trim="host"
              class="mg-bottom maxwidth"
              :invalid-message="$t(error.host)"
              :disabled="stillLoading"
              ref="host"
            />
            <NsTextInput
              :label="$t('settings.sandbox_host')"
              :placeholder="sandboxPlaceholder"
              v-model.trim="sandboxHost"
              :helper-text="$t('settings.sandbox_host_helper')"
              class="mg-bottom maxwidth"
              :invalid-message="$t(error.sandbox_host)"
              :disabled="stillLoading"
              ref="sandbox_host"
            />
            <NsToggle
              value="letsEncrypt"
              :label="core.$t('apps_lets_encrypt.request_https_certificate')"
              v-model="isLetsEncryptEnabled"
              :disabled="stillLoading"
            >
              <template #tooltip>
                <div class="mg-bottom-sm">
                  {{ core.$t("apps_lets_encrypt.lets_encrypt_tips") }}
                </div>
                <div class="mg-bottom-sm">
                  <cv-link @click="goToCertificates">
                    {{ core.$t("apps_lets_encrypt.go_to_tls_certificates") }}
                  </cv-link>
                </div>
              </template>
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsInlineNotification
              v-if="!isLetsEncryptEnabled"
              kind="warning"
              :title="$t('settings.trusted_certificate_title')"
              :description="$t('settings.trusted_certificate_description')"
              :showCloseButton="false"
              class="maxwidth"
            />
            <NsInlineNotification
              v-if="isLetsEncryptCurrentlyEnabled && !isLetsEncryptEnabled"
              kind="warning"
              :title="
                core.$t('apps_lets_encrypt.lets_encrypt_disabled_warning')
              "
              :description="
                core.$t(
                  'apps_lets_encrypt.lets_encrypt_disabled_warning_description',
                  {
                    node: status.node_ui_name
                      ? status.node_ui_name
                      : status.node,
                  }
                )
              "
              :showCloseButton="false"
              class="maxwidth"
            />
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-md">{{ $t("settings.authentication") }}</h4>
            <NsInlineNotification
              v-if="!loading.getConfiguration && !userDomainOptions.length"
              kind="warning"
              :title="$t('settings.no_user_domain_title')"
              :description="$t('settings.no_user_domain_description')"
              :actionLabel="$t('settings.go_to_domains')"
              @action="goToDomains"
              :showCloseButton="false"
              class="maxwidth"
            />
            <template v-else>
              <NsComboBox
                :key="userDomainComboKey"
                v-model="userDomain"
                :title="$t('settings.user_domain')"
                :label="$t('settings.choose_user_domain')"
                :options="userDomainOptions"
                :autoFilter="true"
                :autoHighlight="true"
                :invalid-message="$t(error.user_domain)"
                :disabled="stillLoading"
                class="mg-bottom maxwidth"
                ref="user_domain"
              >
                <template #tooltip>
                  <div class="mg-bottom-sm">
                    <strong>{{ $t("settings.recovery_title") }}</strong>
                  </div>
                  <div>{{ $t("settings.recovery_description") }}</div>
                </template>
              </NsComboBox>
              <NsComboBox
                :key="accessGroupComboKey"
                v-model="accessGroup"
                :title="$t('settings.access_group')"
                :label="
                  loading.listDomainGroups
                    ? $t('common.loading')
                    : $t('settings.choose_access_group')
                "
                :options="accessGroupOptions"
                :autoFilter="true"
                :autoHighlight="true"
                :invalid-message="$t(error.access_group)"
                :helper-text="accessGroupHelper"
                :disabled="
                  stillLoading || loading.listDomainGroups || !userDomain
                "
                class="mg-bottom maxwidth"
                ref="access_group"
              />
              <NsInlineNotification
                v-if="error.listDomainGroups"
                kind="error"
                :title="$t('action.list-domain-groups')"
                :description="error.listDomainGroups"
                :showCloseButton="false"
                class="maxwidth"
              />
              <NsToggle
                value="guest_access"
                :label="$t('settings.guest_access')"
                v-model="isGuestAccessEnabled"
                :disabled="stillLoading"
                class="mg-bottom"
              >
                <template #tooltip>
                  {{ $t("settings.guest_access_tooltip") }}
                </template>
                <template slot="text-left">{{
                  $t("settings.disabled")
                }}</template>
                <template slot="text-right">{{
                  $t("settings.enabled")
                }}</template>
              </NsToggle>
              <!-- guests cannot create anything once every app asks to sign in -->
              <NsToggle
                value="guest_creation"
                :label="$t('settings.guest_creation')"
                v-model="isGuestCreationEnabled"
                :disabled="stillLoading || !isGuestAccessEnabled"
              >
                <template #tooltip>
                  {{ $t("settings.guest_creation_tooltip") }}
                </template>
                <template slot="text-left">{{
                  $t("settings.disabled")
                }}</template>
                <template slot="text-right">{{
                  $t("settings.enabled")
                }}</template>
              </NsToggle>
              <NsInlineNotification
                v-if="!isGuestAccessEnabled || !isGuestCreationEnabled"
                kind="info"
                :title="$t('settings.guest_limits_title')"
                :description="$t('settings.guest_limits_description')"
                :showCloseButton="false"
                class="maxwidth"
              />
            </template>
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-sm">{{ $t("settings.account_security") }}</h4>
            <p class="section-description">
              {{ $t("settings.account_security_description") }}
            </p>
            <NsToggle
              value="otp"
              :label="$t('settings.otp')"
              v-model="isOtpEnabled"
              :disabled="stillLoading"
              class="mg-bottom"
            >
              <template #tooltip>
                {{ $t("settings.otp_tooltip") }}
              </template>
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsToggle
              value="cryptpad_password"
              :label="$t('settings.cryptpad_password')"
              v-model="isCryptpadPasswordEnabled"
              :disabled="stillLoading"
              class="mg-bottom"
            >
              <template #tooltip>
                {{ $t("settings.cryptpad_password_tooltip") }}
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
              :title="$t('settings.cryptpad_password_warning_title')"
              :description="
                $t('settings.cryptpad_password_warning_description')
              "
              :showCloseButton="false"
              class="maxwidth"
            />
            <!-- once set, a CryptPad password cannot be removed: say it before turning the option off -->
            <NsInlineNotification
              v-if="
                isCryptpadPasswordCurrentlyEnabled && !isCryptpadPasswordEnabled
              "
              kind="info"
              :title="$t('settings.cryptpad_password_off_title')"
              :description="$t('settings.cryptpad_password_off_description')"
              :showCloseButton="false"
              class="maxwidth"
            />
            <NsToggle
              value="local_accounts"
              :label="$t('settings.local_accounts')"
              v-model="isLocalAccountsEnabled"
              :disabled="stillLoading"
            >
              <template #tooltip>
                {{ $t("settings.local_accounts_tooltip") }}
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
              :title="$t('settings.local_accounts_warning_title')"
              :description="$t('settings.local_accounts_warning_description')"
              :showCloseButton="false"
              class="maxwidth"
            />
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-sm">{{ $t("settings.administrators") }}</h4>
            <p class="section-description">
              {{ $t("settings.admin_keys_description") }}
            </p>
            <cv-text-area
              :label="$t('settings.admin_keys')"
              v-model="adminKeys"
              :placeholder="$t('settings.admin_keys_placeholder')"
              :helper-text="$t('settings.admin_keys_helper')"
              :invalid-message="$t(error.admin_keys)"
              :disabled="stillLoading"
              class="maxwidth"
              ref="admin_keys"
            />
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <cv-tile light>
            <h4 class="mg-bottom-md">{{ $t("settings.office") }}</h4>
            <NsToggle
              value="office"
              :label="$t('settings.office_editors')"
              v-model="isOfficeEnabled"
              :disabled="stillLoading"
            >
              <template #tooltip>
                {{ $t("settings.office_editors_tooltip") }}
              </template>
              <template slot="text-left">{{
                $t("settings.disabled")
              }}</template>
              <template slot="text-right">{{
                $t("settings.enabled")
              }}</template>
            </NsToggle>
            <NsInlineNotification
              v-if="isOfficeEnabled"
              kind="info"
              :title="$t('settings.office_license_title')"
              :description="$t('settings.office_license_description')"
              :showCloseButton="false"
              class="maxwidth"
            />
          </cv-tile>
        </cv-column>
      </cv-row>
      <cv-row>
        <cv-column>
          <NsInlineNotification
            v-if="error.configureModule"
            kind="error"
            :title="$t('action.configure-module')"
            :description="error.configureModule"
            :showCloseButton="false"
          />
          <NsInlineNotification
            v-if="error.getStatus"
            kind="error"
            :title="$t('action.get-status')"
            :description="error.getStatus"
            :showCloseButton="false"
          />
          <NsInlineNotification
            v-if="validationErrorDetails.length"
            kind="error"
            :title="core.$t('apps_lets_encrypt.cannot_obtain_certificate')"
            :showCloseButton="false"
          >
            <template #description>
              <div class="flex flex-col gap-2">
                <div
                  v-for="(detail, index) in validationErrorDetails"
                  :key="index"
                >
                  {{ detail }}
                </div>
              </div>
            </template>
          </NsInlineNotification>
          <NsButton
            kind="primary"
            :icon="Save20"
            :loading="loading.configureModule"
            :disabled="stillLoading || !userDomainOptions.length"
            >{{ $t("settings.save") }}</NsButton
          >
        </cv-column>
      </cv-row>
    </cv-form>
    <!-- separate form: resetting a code must not save the settings -->
    <cv-row v-if="isOtpCurrentlyEnabled">
      <cv-column>
        <cv-tile light>
          <h4 class="mg-bottom-sm">{{ $t("settings.reset_otp") }}</h4>
          <p class="section-description">
            {{ $t("settings.reset_otp_description") }}
          </p>
          <cv-form @submit.prevent="resetOtp">
            <NsTextInput
              :label="$t('settings.reset_otp_user')"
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
              >{{ $t("settings.reset_otp_button") }}</NsButton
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
  name: "Settings",
  mixins: [
    TaskService,
    IconService,
    UtilService,
    QueryParamService,
    PageTitleService,
  ],
  pageTitle() {
    return this.$t("settings.title") + " - " + this.appName;
  },
  data() {
    return {
      q: {
        page: "settings",
      },
      status: {},
      validationErrorDetails: [],
      urlCheckInterval: null,
      host: "",
      configuredHost: "",
      sandboxHost: "",
      isLetsEncryptEnabled: false,
      isLetsEncryptCurrentlyEnabled: false,
      hasRoute: true,
      userDomain: "",
      userDomains: [],
      accessGroup: "",
      domainGroups: [],
      userDomainComboKey: 0,
      accessGroupComboKey: 0,
      isOfficeEnabled: false,
      isGuestCreationEnabled: true,
      isGuestAccessEnabled: true,
      isOtpEnabled: false,
      isOtpCurrentlyEnabled: false,
      isCryptpadPasswordEnabled: false,
      isCryptpadPasswordCurrentlyEnabled: false,
      isLocalAccountsEnabled: false,
      resetOtpUser: "",
      adminKeys: "",
      loading: {
        getConfiguration: false,
        configureModule: false,
        getStatus: false,
        listDomainGroups: false,
        resetOtp: false,
      },
      error: {
        getConfiguration: "",
        configureModule: "",
        getStatus: "",
        listDomainGroups: "",
        host: "",
        sandbox_host: "",
        lets_encrypt: "",
        user_domain: "",
        access_group: "",
        office: "",
        guest_creation: "",
        guest_access: "",
        admin_keys: "",
        resetOtp: "",
        user: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    accessGroupHelper() {
      // "every user can sign in" would contradict an empty, failed group list
      if (!this.userDomain || this.error.listDomainGroups) {
        return "";
      }
      return this.accessGroup
        ? this.$t("settings.access_group_helper")
        : this.$t("settings.access_group_helper_none");
    },
    stillLoading() {
      return (
        this.loading.getConfiguration ||
        this.loading.configureModule ||
        this.loading.getStatus
      );
    },
    isRouteMissing() {
      // a first configuration has no route yet: only a saved host without route means a clone
      return (
        !this.loading.getConfiguration && this.configuredHost && !this.hasRoute
      );
    },
    sandboxPlaceholder() {
      return this.host
        ? this.host.replace(/^([^.]+)/, "$1-sandbox")
        : "cryptpad-sandbox.example.org";
    },
    userDomainOptions() {
      return this.userDomains.map((domain) => ({
        name: domain,
        label: domain,
        value: domain,
      }));
    },
    accessGroupOptions() {
      // keep the saved group selectable even if the list cannot be loaded
      const groups = new Set(this.domainGroups);
      if (this.accessGroup) {
        groups.add(this.accessGroup);
      }
      return [...groups].sort().map((group) => ({
        name: group,
        label: group,
        value: group,
      }));
    },
  },
  watch: {
    userDomain(newDomain, oldDomain) {
      if (newDomain === oldDomain) {
        return;
      }
      if (oldDomain) {
        this.accessGroup = "";
      }
      this.listDomainGroups();
    },
  },
  created() {
    this.getConfiguration();
    this.getStatus();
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
    goToCertificates() {
      this.core.$router.push("/settings/tls-certificates");
    },
    goToDomains() {
      this.core.$router.push("/domains");
    },
    async getStatus() {
      this.loading.getStatus = true;
      this.error.getStatus = "";
      const taskAction = "get-status";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.getStatusAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.getStatusCompleted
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
        this.error.getStatus = this.getErrorMessage(err);
        this.loading.getStatus = false;
        return;
      }
    },
    getStatusAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.getStatus = this.$t("error.generic_error");
      this.loading.getStatus = false;
    },
    getStatusCompleted(taskContext, taskResult) {
      this.status = taskResult.output;
      this.loading.getStatus = false;
    },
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
        return;
      }
    },
    getConfigurationAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.getConfiguration = this.$t("error.generic_error");
      this.loading.getConfiguration = false;
    },
    getConfigurationCompleted(taskContext, taskResult) {
      const config = taskResult.output;
      this.host = config.host;
      this.configuredHost = config.host;
      this.sandboxHost = config.sandbox_host;
      this.isLetsEncryptEnabled = config.lets_encrypt;
      this.isLetsEncryptCurrentlyEnabled = config.lets_encrypt;
      this.hasRoute = config.has_route;
      this.userDomains = config.user_domains_list;
      // the access group must be set before the domain watcher fires
      this.accessGroup = config.access_group;
      // a deleted domain must be chosen again
      this.userDomain = config.user_domains_list.includes(config.user_domain)
        ? config.user_domain
        : "";
      this.isOfficeEnabled = config.office;
      this.isGuestCreationEnabled = config.guest_creation;
      this.isGuestAccessEnabled = config.guest_access;
      this.isOtpEnabled = config.otp;
      this.isOtpCurrentlyEnabled = config.otp;
      this.isCryptpadPasswordEnabled = config.cryptpad_password;
      this.isCryptpadPasswordCurrentlyEnabled = config.cryptpad_password;
      this.isLocalAccountsEnabled = config.local_accounts;
      this.adminKeys = config.admin_keys.join("\n");
      // NsComboBox does not refresh its selection when options change
      this.userDomainComboKey++;

      this.loading.getConfiguration = false;
      this.focusElement("host");
    },
    async listDomainGroups() {
      this.domainGroups = [];
      this.error.listDomainGroups = "";
      if (!this.userDomain) {
        return;
      }
      this.loading.listDomainGroups = true;
      const taskAction = "list-domain-groups";
      const eventId = this.getUuid();
      this.core.$root.$once(
        `${taskAction}-aborted-${eventId}`,
        this.listDomainGroupsAborted
      );
      this.core.$root.$once(
        `${taskAction}-completed-${eventId}`,
        this.listDomainGroupsCompleted
      );
      const res = await to(
        this.createClusterTaskForApp({
          action: taskAction,
          data: { domain: this.userDomain },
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
        this.error.listDomainGroups = this.getErrorMessage(err);
        this.loading.listDomainGroups = false;
        return;
      }
    },
    listDomainGroupsAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.listDomainGroups = this.$t("error.generic_error");
      this.loading.listDomainGroups = false;
    },
    listDomainGroupsCompleted(taskContext, taskResult) {
      // ignore a late answer for a domain that is no longer selected
      if (taskContext.data.domain !== this.userDomain) {
        return;
      }
      this.domainGroups = taskResult.output.groups.map((g) => g.group);
      // NsComboBox does not refresh its selection when options change
      this.accessGroupComboKey++;
      this.loading.listDomainGroups = false;
    },
    validateConfigureModule() {
      this.clearErrors(this);
      this.validationErrorDetails = [];
      let isValidationOk = true;

      const fail = (field, message) => {
        this.error[field] = message;
        if (isValidationOk) {
          this.focusElement(field);
        }
        isValidationOk = false;
      };

      if (!this.host) {
        fail("host", "common.required");
      }
      if (!this.sandboxHost) {
        fail("sandbox_host", "common.required");
      } else if (this.sandboxHost === this.host) {
        fail("sandbox_host", "settings.sandbox_host_must_differ");
      }
      if (!this.userDomain) {
        fail("user_domain", "common.required");
      }
      return isValidationOk;
    },
    configureModuleValidationFailed(validationErrors) {
      this.loading.configureModule = false;
      let focusAlreadySet = false;
      for (const validationError of validationErrors) {
        const param = validationError.parameter;
        if (validationError.details) {
          this.validationErrorDetails = validationError.details
            .split("\n")
            .filter((detail) => detail.trim() !== "");
        } else {
          this.error[param] = this.$t("settings." + validationError.error);
          if (!focusAlreadySet) {
            this.focusElement(param);
            focusAlreadySet = true;
          }
        }
      }
    },
    async configureModule() {
      if (!this.validateConfigureModule()) {
        return;
      }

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

      const res = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            host: this.host,
            sandbox_host: this.sandboxHost,
            lets_encrypt: this.isLetsEncryptEnabled,
            user_domain: this.userDomain,
            access_group: this.accessGroup || "",
            office: this.isOfficeEnabled,
            guest_creation: this.isGuestCreationEnabled,
            guest_access: this.isGuestAccessEnabled,
            otp: this.isOtpEnabled,
            cryptpad_password: this.isCryptpadPasswordEnabled,
            local_accounts: this.isLocalAccountsEnabled,
            admin_keys: this.adminKeys
              .split("\n")
              .map((key) => key.trim())
              .filter((key) => key),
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
        return;
      }
    },
    configureModuleAborted(taskResult, taskContext) {
      console.error(`${taskContext.action} aborted`, taskResult);
      this.error.configureModule = this.$t("error.generic_error");
      this.loading.configureModule = false;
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
            title: this.$t("settings.reset_otp_task", {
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
      this.error.user = "settings." + validationErrors[0].error;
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

.mg-bottom-md {
  margin-bottom: $spacing-05;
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

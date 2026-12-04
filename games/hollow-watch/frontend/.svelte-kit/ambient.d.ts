
// this file is generated — do not edit it


/// <reference types="@sveltejs/kit" />

/**
 * Environment variables [loaded by Vite](https://vitejs.dev/guide/env-and-mode.html#env-files) from `.env` files and `process.env`. Like [`$env/dynamic/private`](https://svelte.dev/docs/kit/$env-dynamic-private), this module cannot be imported into client-side code. This module only includes variables that _do not_ begin with [`config.kit.env.publicPrefix`](https://svelte.dev/docs/kit/configuration#env) _and do_ start with [`config.kit.env.privatePrefix`](https://svelte.dev/docs/kit/configuration#env) (if configured).
 * 
 * _Unlike_ [`$env/dynamic/private`](https://svelte.dev/docs/kit/$env-dynamic-private), the values exported from this module are statically injected into your bundle at build time, enabling optimisations like dead code elimination.
 * 
 * ```ts
 * import { API_KEY } from '$env/static/private';
 * ```
 * 
 * Note that all environment variables referenced in your code should be declared (for example in an `.env` file), even if they don't have a value until the app is deployed:
 * 
 * ```
 * MY_FEATURE_FLAG=""
 * ```
 * 
 * You can override `.env` values from the command line like so:
 * 
 * ```bash
 * MY_FEATURE_FLAG="enabled" npm run dev
 * ```
 */
declare module '$env/static/private' {
	export const AI_AGENT: string;
	export const ALLUSERSPROFILE: string;
	export const AMDRMSDKPATH: string;
	export const APPDATA: string;
	export const BASE_URL: string;
	export const BROWSERBASE_ADVANCED_STEALTH: string;
	export const BROWSERBASE_PROXIES: string;
	export const BROWSER_INACTIVITY_TIMEOUT: string;
	export const BROWSER_SESSION_TIMEOUT: string;
	export const CLIENTNAME: string;
	export const COMMONPROGRAMFILES: string;
	export const COMMONPROGRAMW6432: string;
	export const COMPUTERNAME: string;
	export const COMSPEC: string;
	export const CONFIG_SITE: string;
	export const DEV: string;
	export const DISCORD_IGNORE_NO_MENTION: string;
	export const DRIVERDATA: string;
	export const EDITOR: string;
	export const EFC_8648_1262719628: string;
	export const EFC_8648_1592913036: string;
	export const EFC_8648_2283032206: string;
	export const EFC_8648_2775293581: string;
	export const EFC_8648_3789132940: string;
	export const EFC_8648_4126798990: string;
	export const FPS_BROWSER_APP_PROFILE_STRING: string;
	export const FPS_BROWSER_USER_PROFILE_STRING: string;
	export const GATEWAY_ON_ALL_ADAPTERS_DOWN: string;
	export const GROUP_SESSIONS_PER_USER: string;
	export const HERMES_AGENT: string;
	export const HERMES_CRON_SESSION: string;
	export const HERMES_DELEGATED_CHILD_CONTEXT: string;
	export const HERMES_EXEC_ASK: string;
	export const HERMES_GATEWAY_BUSY_INPUT_MODE: string;
	export const HERMES_GATEWAY_DETACHED: string;
	export const HERMES_GATEWAY_PLATFORM_CONNECT_TIMEOUT: string;
	export const HERMES_HOME: string;
	export const HERMES_MAX_ITERATIONS: string;
	export const HERMES_MEDIA_DELIVERY_STRICT: string;
	export const HERMES_MEDIA_TRUST_RECENT_FILES: string;
	export const HERMES_MEDIA_TRUST_RECENT_SECONDS: string;
	export const HERMES_QUIET: string;
	export const HERMES_REAL_HOME: string;
	export const HERMES_SESSION_ACTOR_ID: string;
	export const HERMES_SESSION_ACTOR_NAME: string;
	export const HERMES_SESSION_CHAT_ID: string;
	export const HERMES_SESSION_CHAT_NAME: string;
	export const HERMES_SESSION_CHAT_TYPE: string;
	export const HERMES_SESSION_ID: string;
	export const HERMES_SESSION_KEY: string;
	export const HERMES_SESSION_MESSAGE_ID: string;
	export const HERMES_SESSION_PARENT_CHAT_ID: string;
	export const HERMES_SESSION_PLATFORM: string;
	export const HERMES_SESSION_PROFILE: string;
	export const HERMES_SESSION_SCOPE_ID: string;
	export const HERMES_SESSION_SOURCE: string;
	export const HERMES_SESSION_THREAD_ID: string;
	export const HERMES_SESSION_USER_ID: string;
	export const HERMES_SESSION_USER_ID_ALT: string;
	export const HERMES_SESSION_USER_NAME: string;
	export const HERMES_STARTUP_WATCHDOG_TIMEOUT_S: string;
	export const HERMES_TURN_LEASE_TIMEOUT: string;
	export const HERMES_UI_SESSION_ID: string;
	export const HOME: string;
	export const HOMEDRIVE: string;
	export const HOMEPATH: string;
	export const HOSTNAME: string;
	export const IMAGE_TOOLS_DEBUG: string;
	export const INFOPATH: string;
	export const INIT_CWD: string;
	export const LANG: string;
	export const LOCALAPPDATA: string;
	export const LOGONSERVER: string;
	export const MANPATH: string;
	export const MESHY_API_KEY: string;
	export const MOA_TOOLS_DEBUG: string;
	export const MODE: string;
	export const MSYS2_ARG_CONV_EXCL: string;
	export const MSYSTEM: string;
	export const MSYSTEM_CARCH: string;
	export const MSYSTEM_CHOST: string;
	export const MSYSTEM_PREFIX: string;
	export const MSYS_NO_PATHCONV: string;
	export const NODE: string;
	export const NODE_ENV: string;
	export const NODE_PATH: string;
	export const NOTION_API_KEY: string;
	export const npm_command: string;
	export const npm_config_node_gyp: string;
	export const npm_config_user_agent: string;
	export const npm_execpath: string;
	export const npm_lifecycle_event: string;
	export const npm_lifecycle_script: string;
	export const npm_node_execpath: string;
	export const npm_package_json: string;
	export const npm_package_name: string;
	export const npm_package_version: string;
	export const NUMBER_OF_PROCESSORS: string;
	export const ONEDRIVE: string;
	export const ORIGINAL_PATH: string;
	export const ORIGINAL_TEMP: string;
	export const ORIGINAL_TMP: string;
	export const OS: string;
	export const PATH: string;
	export const PATHEXT: string;
	export const PKG_CONFIG_PATH: string;
	export const pnpm_config_verify_deps_before_run: string;
	export const PNPM_SCRIPT_SRC_DIR: string;
	export const POWERSHELL_TELEMETRY_OPTOUT: string;
	export const PROCESSOR_ARCHITECTURE: string;
	export const PROCESSOR_IDENTIFIER: string;
	export const PROCESSOR_LEVEL: string;
	export const PROCESSOR_REVISION: string;
	export const PROD: string;
	export const PROGRAMDATA: string;
	export const PROGRAMFILES: string;
	export const PROGRAMW6432: string;
	export const PROMPT: string;
	export const PS1: string;
	export const PSMODULEPATH: string;
	export const PUBLIC: string;
	export const PWD: string;
	export const PYTHONIOENCODING: string;
	export const PYTHONUNBUFFERED: string;
	export const PYTHONUTF8: string;
	export const SESSIONNAME: string;
	export const SHELL: string;
	export const SHLVL: string;
	export const SYSTEMDRIVE: string;
	export const SYSTEMROOT: string;
	export const TEMP: string;
	export const TERM: string;
	export const TERMINAL_CONTAINER_CPU: string;
	export const TERMINAL_CONTAINER_DISK: string;
	export const TERMINAL_CONTAINER_MEMORY: string;
	export const TERMINAL_CONTAINER_PERSISTENT: string;
	export const TERMINAL_CWD: string;
	export const TERMINAL_DAYTONA_IMAGE: string;
	export const TERMINAL_DEGRADED_MODE: string;
	export const TERMINAL_DOCKER_ENV: string;
	export const TERMINAL_DOCKER_EXTRA_ARGS: string;
	export const TERMINAL_DOCKER_FORWARD_ENV: string;
	export const TERMINAL_DOCKER_IMAGE: string;
	export const TERMINAL_DOCKER_IMAGE_PINNED: string;
	export const TERMINAL_DOCKER_MOUNT_CWD_TO_WORKSPACE: string;
	export const TERMINAL_DOCKER_NETWORK: string;
	export const TERMINAL_DOCKER_RUN_AS_HOST_USER: string;
	export const TERMINAL_DOCKER_SHARED_CONTAINER_KEY: string;
	export const TERMINAL_DOCKER_SHM_SIZE: string;
	export const TERMINAL_DOCKER_SNAP_COMPAT: string;
	export const TERMINAL_DOCKER_VOLUMES: string;
	export const TERMINAL_ENV: string;
	export const TERMINAL_HOME_MODE: string;
	export const TERMINAL_LIFETIME_SECONDS: string;
	export const TERMINAL_MODAL_IMAGE: string;
	export const TERMINAL_MODAL_MODE: string;
	export const TERMINAL_PERSISTENT_SHELL: string;
	export const TERMINAL_TEMP_DIR: string;
	export const TERMINAL_TIMEOUT: string;
	export const TERMINAL_VERCEL_IMAGE: string;
	export const TERMINAL_VERCEL_RUNTIME: string;
	export const TEST: string;
	export const TMP: string;
	export const TMPDIR: string;
	export const USERDOMAIN: string;
	export const USERDOMAIN_ROAMINGPROFILE: string;
	export const USERNAME: string;
	export const USERPROFILE: string;
	export const VISION_TOOLS_DEBUG: string;
	export const VITEST: string;
	export const WEB_TOOLS_DEBUG: string;
	export const WINDIR: string;
	export const _: string;
	export const _CONFIG_VERSION: string;
	export const _HERMES_GATEWAY: string;
}

/**
 * Similar to [`$env/static/private`](https://svelte.dev/docs/kit/$env-static-private), except that it only includes environment variables that begin with [`config.kit.env.publicPrefix`](https://svelte.dev/docs/kit/configuration#env) (which defaults to `PUBLIC_`), and can therefore safely be exposed to client-side code.
 * 
 * Values are replaced statically at build time.
 * 
 * ```ts
 * import { PUBLIC_BASE_URL } from '$env/static/public';
 * ```
 */
declare module '$env/static/public' {
	
}

/**
 * This module provides access to runtime environment variables, as defined by the platform you're running on. For example if you're using [`adapter-node`](https://github.com/sveltejs/kit/tree/main/packages/adapter-node) (or running [`vite preview`](https://svelte.dev/docs/kit/cli)), this is equivalent to `process.env`. This module only includes variables that _do not_ begin with [`config.kit.env.publicPrefix`](https://svelte.dev/docs/kit/configuration#env) _and do_ start with [`config.kit.env.privatePrefix`](https://svelte.dev/docs/kit/configuration#env) (if configured).
 * 
 * This module cannot be imported into client-side code.
 * 
 * Dynamic environment variables cannot be used during prerendering.
 * 
 * ```ts
 * import { env } from '$env/dynamic/private';
 * console.log(env.DEPLOYMENT_SPECIFIC_VARIABLE);
 * ```
 * 
 * > In `dev`, `$env/dynamic` always includes environment variables from `.env`. In `prod`, this behavior will depend on your adapter.
 */
declare module '$env/dynamic/private' {
	export const env: {
		AI_AGENT: string;
		ALLUSERSPROFILE: string;
		AMDRMSDKPATH: string;
		APPDATA: string;
		BASE_URL: string;
		BROWSERBASE_ADVANCED_STEALTH: string;
		BROWSERBASE_PROXIES: string;
		BROWSER_INACTIVITY_TIMEOUT: string;
		BROWSER_SESSION_TIMEOUT: string;
		CLIENTNAME: string;
		COMMONPROGRAMFILES: string;
		COMMONPROGRAMW6432: string;
		COMPUTERNAME: string;
		COMSPEC: string;
		CONFIG_SITE: string;
		DEV: string;
		DISCORD_IGNORE_NO_MENTION: string;
		DRIVERDATA: string;
		EDITOR: string;
		EFC_8648_1262719628: string;
		EFC_8648_1592913036: string;
		EFC_8648_2283032206: string;
		EFC_8648_2775293581: string;
		EFC_8648_3789132940: string;
		EFC_8648_4126798990: string;
		FPS_BROWSER_APP_PROFILE_STRING: string;
		FPS_BROWSER_USER_PROFILE_STRING: string;
		GATEWAY_ON_ALL_ADAPTERS_DOWN: string;
		GROUP_SESSIONS_PER_USER: string;
		HERMES_AGENT: string;
		HERMES_CRON_SESSION: string;
		HERMES_DELEGATED_CHILD_CONTEXT: string;
		HERMES_EXEC_ASK: string;
		HERMES_GATEWAY_BUSY_INPUT_MODE: string;
		HERMES_GATEWAY_DETACHED: string;
		HERMES_GATEWAY_PLATFORM_CONNECT_TIMEOUT: string;
		HERMES_HOME: string;
		HERMES_MAX_ITERATIONS: string;
		HERMES_MEDIA_DELIVERY_STRICT: string;
		HERMES_MEDIA_TRUST_RECENT_FILES: string;
		HERMES_MEDIA_TRUST_RECENT_SECONDS: string;
		HERMES_QUIET: string;
		HERMES_REAL_HOME: string;
		HERMES_SESSION_ACTOR_ID: string;
		HERMES_SESSION_ACTOR_NAME: string;
		HERMES_SESSION_CHAT_ID: string;
		HERMES_SESSION_CHAT_NAME: string;
		HERMES_SESSION_CHAT_TYPE: string;
		HERMES_SESSION_ID: string;
		HERMES_SESSION_KEY: string;
		HERMES_SESSION_MESSAGE_ID: string;
		HERMES_SESSION_PARENT_CHAT_ID: string;
		HERMES_SESSION_PLATFORM: string;
		HERMES_SESSION_PROFILE: string;
		HERMES_SESSION_SCOPE_ID: string;
		HERMES_SESSION_SOURCE: string;
		HERMES_SESSION_THREAD_ID: string;
		HERMES_SESSION_USER_ID: string;
		HERMES_SESSION_USER_ID_ALT: string;
		HERMES_SESSION_USER_NAME: string;
		HERMES_STARTUP_WATCHDOG_TIMEOUT_S: string;
		HERMES_TURN_LEASE_TIMEOUT: string;
		HERMES_UI_SESSION_ID: string;
		HOME: string;
		HOMEDRIVE: string;
		HOMEPATH: string;
		HOSTNAME: string;
		IMAGE_TOOLS_DEBUG: string;
		INFOPATH: string;
		INIT_CWD: string;
		LANG: string;
		LOCALAPPDATA: string;
		LOGONSERVER: string;
		MANPATH: string;
		MESHY_API_KEY: string;
		MOA_TOOLS_DEBUG: string;
		MODE: string;
		MSYS2_ARG_CONV_EXCL: string;
		MSYSTEM: string;
		MSYSTEM_CARCH: string;
		MSYSTEM_CHOST: string;
		MSYSTEM_PREFIX: string;
		MSYS_NO_PATHCONV: string;
		NODE: string;
		NODE_ENV: string;
		NODE_PATH: string;
		NOTION_API_KEY: string;
		npm_command: string;
		npm_config_node_gyp: string;
		npm_config_user_agent: string;
		npm_execpath: string;
		npm_lifecycle_event: string;
		npm_lifecycle_script: string;
		npm_node_execpath: string;
		npm_package_json: string;
		npm_package_name: string;
		npm_package_version: string;
		NUMBER_OF_PROCESSORS: string;
		ONEDRIVE: string;
		ORIGINAL_PATH: string;
		ORIGINAL_TEMP: string;
		ORIGINAL_TMP: string;
		OS: string;
		PATH: string;
		PATHEXT: string;
		PKG_CONFIG_PATH: string;
		pnpm_config_verify_deps_before_run: string;
		PNPM_SCRIPT_SRC_DIR: string;
		POWERSHELL_TELEMETRY_OPTOUT: string;
		PROCESSOR_ARCHITECTURE: string;
		PROCESSOR_IDENTIFIER: string;
		PROCESSOR_LEVEL: string;
		PROCESSOR_REVISION: string;
		PROD: string;
		PROGRAMDATA: string;
		PROGRAMFILES: string;
		PROGRAMW6432: string;
		PROMPT: string;
		PS1: string;
		PSMODULEPATH: string;
		PUBLIC: string;
		PWD: string;
		PYTHONIOENCODING: string;
		PYTHONUNBUFFERED: string;
		PYTHONUTF8: string;
		SESSIONNAME: string;
		SHELL: string;
		SHLVL: string;
		SYSTEMDRIVE: string;
		SYSTEMROOT: string;
		TEMP: string;
		TERM: string;
		TERMINAL_CONTAINER_CPU: string;
		TERMINAL_CONTAINER_DISK: string;
		TERMINAL_CONTAINER_MEMORY: string;
		TERMINAL_CONTAINER_PERSISTENT: string;
		TERMINAL_CWD: string;
		TERMINAL_DAYTONA_IMAGE: string;
		TERMINAL_DEGRADED_MODE: string;
		TERMINAL_DOCKER_ENV: string;
		TERMINAL_DOCKER_EXTRA_ARGS: string;
		TERMINAL_DOCKER_FORWARD_ENV: string;
		TERMINAL_DOCKER_IMAGE: string;
		TERMINAL_DOCKER_IMAGE_PINNED: string;
		TERMINAL_DOCKER_MOUNT_CWD_TO_WORKSPACE: string;
		TERMINAL_DOCKER_NETWORK: string;
		TERMINAL_DOCKER_RUN_AS_HOST_USER: string;
		TERMINAL_DOCKER_SHARED_CONTAINER_KEY: string;
		TERMINAL_DOCKER_SHM_SIZE: string;
		TERMINAL_DOCKER_SNAP_COMPAT: string;
		TERMINAL_DOCKER_VOLUMES: string;
		TERMINAL_ENV: string;
		TERMINAL_HOME_MODE: string;
		TERMINAL_LIFETIME_SECONDS: string;
		TERMINAL_MODAL_IMAGE: string;
		TERMINAL_MODAL_MODE: string;
		TERMINAL_PERSISTENT_SHELL: string;
		TERMINAL_TEMP_DIR: string;
		TERMINAL_TIMEOUT: string;
		TERMINAL_VERCEL_IMAGE: string;
		TERMINAL_VERCEL_RUNTIME: string;
		TEST: string;
		TMP: string;
		TMPDIR: string;
		USERDOMAIN: string;
		USERDOMAIN_ROAMINGPROFILE: string;
		USERNAME: string;
		USERPROFILE: string;
		VISION_TOOLS_DEBUG: string;
		VITEST: string;
		WEB_TOOLS_DEBUG: string;
		WINDIR: string;
		_: string;
		_CONFIG_VERSION: string;
		_HERMES_GATEWAY: string;
		[key: `PUBLIC_${string}`]: undefined;
		[key: `${string}`]: string | undefined;
	}
}

/**
 * Similar to [`$env/dynamic/private`](https://svelte.dev/docs/kit/$env-dynamic-private), but only includes variables that begin with [`config.kit.env.publicPrefix`](https://svelte.dev/docs/kit/configuration#env) (which defaults to `PUBLIC_`), and can therefore safely be exposed to client-side code.
 * 
 * Note that public dynamic environment variables must all be sent from the server to the client, causing larger network requests — when possible, use `$env/static/public` instead.
 * 
 * Dynamic environment variables cannot be used during prerendering.
 * 
 * ```ts
 * import { env } from '$env/dynamic/public';
 * console.log(env.PUBLIC_DEPLOYMENT_SPECIFIC_VARIABLE);
 * ```
 */
declare module '$env/dynamic/public' {
	export const env: {
		[key: `PUBLIC_${string}`]: string | undefined;
	}
}

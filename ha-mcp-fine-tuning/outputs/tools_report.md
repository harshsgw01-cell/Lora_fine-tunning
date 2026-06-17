# HA MCP Tools Inventory Report

**Total tools**: 83
**Total categories**: 27

**Total parameters**: 433
**Total required parameters**: 69

## Category Breakdown
- **Add-ons**: 2 tools
- **Areas & Floors**: 3 tools
- **Assist**: 1 tools
- **Automations**: 3 tools
- **Blueprints**: 2 tools
- **Calendar**: 3 tools
- **Camera**: 1 tools
- **Dashboard**: 1 tools
- **Dashboards**: 6 tools
- **Device Registry**: 3 tools
- **Energy**: 1 tools
- **Entity Registry**: 4 tools
- **Files**: 4 tools
- **Groups**: 3 tools
- **HACS**: 2 tools
- **Helper Entities**: 3 tools
- **History & Statistics**: 3 tools
- **Integrations**: 3 tools
- **Labels & Categories**: 6 tools
- **Scenes**: 3 tools
- **Scripts**: 3 tools
- **Search & Discovery**: 3 tools
- **Service & Device Control**: 5 tools
- **System**: 6 tools
- **Todo Lists**: 3 tools
- **Utilities**: 3 tools
- **Zones**: 3 tools

## Tool List

### ha_get_addon
- **Title**: Get Add-ons
- **Category**: Add-ons
- **Read-only**: True
- **Parameters**: 5 (0 required)
- **Description**: Get Home Assistant add-ons - list installed, available, or get details for one.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | source | Literal | No | - |  |
  | slug | str | None | No | - |  |
  | include_stats | bool | No | False |  |
  | repository | str | None | No | - |  |
  | query | str | None | No | - |  |

### ha_manage_addon
- **Title**: Manage Add-on
- **Category**: Add-ons
- **Read-only**: False
- **Parameters**: 23 (0 required)
- **Description**: Manage a Home Assistant add-on — update its configuration or call its internal API.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | slug | str | No |  |  |
  | path | str | None | No | - |  |
  | method | str | No | GET |  |
  | body | dict | No | - |  |
  | debug | bool | No | False |  |
  | port | int | None | No | - |  |
  | offset | int | No | 0 |  |
  | limit | int | None | No | - |  |
  | websocket | bool | No | False |  |
  | wait_for_close | bool | No | True |  |
  | message_limit | int | None | No | - |  |
  | message_offset | int | No | 0 |  |
  | summarize | bool | No | True |  |
  | python_transform | str | None | No | - |  |
  | options | dict | No | - |  |
  | network | dict | No | - |  |
  | boot | str | None | No | - |  |
  | auto_update | bool | None | No | - |  |
  | watchdog | bool | None | No | - |  |
  | array_patch | dict | No | - |  |
  | request_headers | dict | No | - |  |
  | action | str | None | No | - |  |
  | repository | str | None | No | - |  |

### ha_list_floors_areas
- **Title**: List Floors and Areas
- **Category**: Areas & Floors
- **Read-only**: True
- **Parameters**: 2 (0 required)
- **Description**: List floors sorted by level ascending, each with their assigned areas nested, plus areas without a floor.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | fields | str | None | No | - |  |
  | area_fields | str | None | No | - |  |

### ha_remove_area_or_floor
- **Title**: Remove Area or Floor
- **Category**: Areas & Floors
- **Read-only**: False
- **Parameters**: 2 (2 required)
- **Description**: Remove a Home Assistant area or floor.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | kind | Literal | Yes | - |  |
  | id | str | Yes | - |  |

### ha_set_area_or_floor
- **Title**: Create or Update Area or Floor
- **Category**: Areas & Floors
- **Read-only**: False
- **Parameters**: 8 (1 required)
- **Description**: Create or update a Home Assistant area or floor.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | kind | Literal | Yes | - |  |
  | name | str | None | No | - |  |
  | id | str | None | No | - |  |
  | floor_id | str | None | No | - |  |
  | level | int | None | No | - |  |
  | icon | str | None | No | - |  |
  | aliases | str | None | No | - |  |
  | picture | str | None | No | - |  |

### ha_manage_pipeline
- **Title**: Manage Assist Pipeline
- **Category**: Assist
- **Read-only**: False
- **Parameters**: 16 (1 required)
- **Description**: Manage Home Assistant Assist pipelines.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | action | PipelineAction | Yes | - |  |
  | pipeline_id | str | None | No | - |  |
  | name | str | None | No | - |  |
  | conversation_engine | str | None | No | - |  |
  | base_pipeline_id | str | None | No | - |  |
  | conversation_language | str | None | No | - |  |
  | language | str | None | No | - |  |
  | stt_engine | str | None | No | - |  |
  | stt_language | str | None | No | - |  |
  | tts_engine | str | None | No | - |  |
  | tts_language | str | None | No | - |  |
  | tts_voice | str | None | No | - |  |
  | wake_word_entity | str | None | No | - |  |
  | wake_word_id | str | None | No | - |  |
  | prefer_local_intents | bool | None | No | - |  |
  | make_preferred | bool | No | False |  |

### ha_config_get_automation
- **Title**: Get Automation Config
- **Category**: Automations
- **Read-only**: True
- **Parameters**: 1 (1 required)
- **Description**: Retrieve Home Assistant automation configuration.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | identifier | str | Yes | - |  |

### ha_config_remove_automation
- **Title**: Remove Automation
- **Category**: Automations
- **Read-only**: False
- **Parameters**: 2 (1 required)
- **Description**: Delete a Home Assistant automation.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | identifier | str | Yes | - |  |
  | wait | bool | No | True |  |

### ha_config_set_automation
- **Title**: Create or Update Automation
- **Category**: Automations
- **Read-only**: False
- **Parameters**: 6 (0 required)
- **Description**: Create or update a Home Assistant automation. MUST call ha_get_skill_guide first.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | config | dict | No | - |  |
  | identifier | str | None | No | - |  |
  | python_transform | str | None | No | - |  |
  | config_hash | str | None | No | - |  |
  | category | str | None | No | - |  |
  | wait | bool | No | True |  |

### ha_get_blueprint
- **Title**: Get Blueprint
- **Category**: Blueprints
- **Read-only**: True
- **Parameters**: 2 (0 required)
- **Description**: Get blueprint information - list all blueprints or get details for a specific one.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | path | str | None | No | - |  |
  | domain | str | No | automation |  |

### ha_import_blueprint
- **Title**: Import Blueprint
- **Category**: Blueprints
- **Read-only**: False
- **Parameters**: 1 (1 required)
- **Description**: Import a blueprint from a URL.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | url | str | Yes | - |  |

### ha_config_get_calendar_events
- **Title**: Get Calendar Events
- **Category**: Calendar
- **Read-only**: True
- **Parameters**: 4 (1 required)
- **Description**: Retrieve calendar events from a calendar entity.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |
  | start | str | None | No | - |  |
  | end | str | None | No | - |  |
  | max_results | int | No | 20 |  |

### ha_config_remove_calendar_event
- **Title**: Remove Calendar Event
- **Category**: Calendar
- **Read-only**: False
- **Parameters**: 4 (2 required)
- **Description**: Delete an event from a calendar.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |
  | uid | str | Yes | - |  |
  | recurrence_id | str | None | No | - |  |
  | recurrence_range | str | None | No | - |  |

### ha_config_set_calendar_event
- **Title**: Create or Update Calendar Event
- **Category**: Calendar
- **Read-only**: False
- **Parameters**: 6 (4 required)
- **Description**: Create a new event in a calendar.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |
  | summary | str | Yes | - |  |
  | start | str | Yes | - |  |
  | end | str | Yes | - |  |
  | description | str | None | No | - |  |
  | location | str | None | No | - |  |

### ha_get_camera_image
- **Title**: Get Camera Image
- **Category**: Camera
- **Read-only**: True
- **Parameters**: 3 (1 required)
- **Description**: Retrieve a snapshot image from a Home Assistant camera entity.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |
  | width | int | None | No | - |  |
  | height | int | None | No | - |  |

### ha_get_dashboard_screenshot
- **Title**: Get Dashboard Screenshot
- **Category**: Dashboard
- **Read-only**: True
- **Parameters**: 6 (1 required)
- **Description**: Get a rendered PNG image of a Home Assistant Lovelace dashboard view.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | dashboard_path | str | Yes | - |  |
  | width | int | No | - |  |
  | height | int | No | - |  |
  | zoom | float | No | 1.0 |  |
  | wait_ms | int | No | - |  |
  | full_page | bool | No | False |  |

### ha_config_delete_dashboard
- **Title**: Delete Dashboard
- **Category**: Dashboards
- **Read-only**: False
- **Parameters**: 1 (1 required)
- **Description**: Delete a storage-mode dashboard completely.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | url_path | str | Yes | - |  |

### ha_config_delete_dashboard_resource
- **Title**: Delete Dashboard Resource
- **Category**: Dashboards
- **Read-only**: False
- **Parameters**: 1 (1 required)
- **Description**: Delete a dashboard resource.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | resource_id | str | Yes | - |  |

### ha_config_get_dashboard
- **Title**: Get Dashboard
- **Category**: Dashboards
- **Read-only**: True
- **Parameters**: 9 (0 required)
- **Description**: Get dashboard info - list all dashboards, get config, or search for cards.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | url_path | str | None | No | - |  |
  | list_only | bool | No | False |  |
  | force_reload | bool | No | False |  |
  | entity_id | str | None | No | - |  |
  | card_type | str | None | No | - |  |
  | heading | str | None | No | - |  |
  | include_config | bool | No | False |  |
  | include_screenshot | bool | No | False |  |
  | full_page | bool | No | False |  |

### ha_config_list_dashboard_resources
- **Title**: List Dashboard Resources
- **Category**: Dashboards
- **Read-only**: True
- **Parameters**: 1 (0 required)
- **Description**: List all Lovelace dashboard resources (custom cards, themes, CSS/JS).
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | include_content | bool | No | False |  |

### ha_config_set_dashboard
- **Title**: Create or Update Dashboard
- **Category**: Dashboards
- **Read-only**: False
- **Parameters**: 10 (1 required)
- **Description**: Create or update a Home Assistant dashboard. MUST call ha_get_skill_guide first.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | url_path | str | Yes | - |  |
  | config | dict | No | - |  |
  | python_transform | str | None | No | - |  |
  | config_hash | str | None | No | - |  |
  | title | str | None | No | - |  |
  | icon | str | None | No | - |  |
  | require_admin | bool | None | No | - |  |
  | show_in_sidebar | bool | None | No | - |  |
  | return_screenshot | bool | No | False |  |
  | full_page | bool | No | False |  |

### ha_config_set_dashboard_resource
- **Title**: Set Dashboard Resource
- **Category**: Dashboards
- **Read-only**: False
- **Parameters**: 4 (0 required)
- **Description**: Create or update a dashboard resource (inline code or external URL).
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | content | str | None | No | - |  |
  | url | str | None | No | - |  |
  | resource_type | Literal | No | module |  |
  | resource_id | str | None | No | - |  |

### ha_get_device
- **Title**: Get Device (incl. Zigbee/ZHA/Z2M and Z-Wave)
- **Category**: Device Registry
- **Read-only**: True
- **Parameters**: 8 (0 required)
- **Description**: Get device information with pagination, including Zigbee (ZHA/Z2M) and Z-Wave JS devices.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | device_id | str | None | No | - |  |
  | entity_id | str | None | No | - |  |
  | integration | str | None | No | - |  |
  | area_id | str | None | No | - |  |
  | manufacturer | str | None | No | - |  |
  | limit | int | No | 50 |  |
  | offset | int | No | 0 |  |
  | detail_level | Literal | No | summary |  |

### ha_remove_device
- **Title**: Remove Device
- **Category**: Device Registry
- **Read-only**: False
- **Parameters**: 1 (1 required)
- **Description**: Remove an orphaned device from the Home Assistant device registry.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | device_id | str | Yes | - |  |

### ha_set_device
- **Title**: Set Device
- **Category**: Device Registry
- **Read-only**: False
- **Parameters**: 5 (1 required)
- **Description**: Update device properties such as name, area, disabled state, or labels.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | device_id | str | Yes | - |  |
  | name | str | None | No | - |  |
  | area_id | str | None | No | - |  |
  | disabled_by | str | None | No | - |  |
  | labels | str | None | No | - |  |

### ha_manage_energy_prefs
- **Title**: Manage Energy Dashboard Preferences
- **Category**: Energy
- **Read-only**: False
- **Parameters**: 9 (1 required)
- **Description**: Manage the Home Assistant Energy Dashboard preferences.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | mode | Literal | Yes | - |  |
  | config | dict | No | - |  |
  | config_hash | str | No | - |  |
  | dry_run | bool | No | False |  |
  | stat_consumption | str | None | No | - |  |
  | name | str | None | No | - |  |
  | included_in_stat | str | None | No | - |  |
  | water | bool | No | False |  |
  | source | dict | No | - |  |

### ha_get_entity
- **Title**: Get Entity
- **Category**: Entity Registry
- **Read-only**: True
- **Parameters**: 1 (1 required)
- **Description**: Get entity registry information for one or more entities.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |

### ha_get_entity_exposure
- **Title**: Get Entity Exposure
- **Category**: Entity Registry
- **Read-only**: True
- **Parameters**: 2 (0 required)
- **Description**: Get entity exposure settings - list all or get settings for a specific entity.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | None | No | - |  |
  | assistant | str | None | No | - |  |

### ha_remove_entity
- **Title**: Remove Entity
- **Category**: Entity Registry
- **Read-only**: False
- **Parameters**: 1 (1 required)
- **Description**: Remove an entity from the Home Assistant entity registry.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |

### ha_set_entity
- **Title**: Set Entity
- **Category**: Entity Registry
- **Read-only**: False
- **Parameters**: 15 (1 required)
- **Description**: Update entity properties in the entity registry.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |
  | area_id | str | None | No | - |  |
  | name | str | None | No | - |  |
  | icon | str | None | No | - |  |
  | device_class | str | None | No | - |  |
  | options | dict | No | - |  |
  | enabled | bool | None | No | - |  |
  | hidden | bool | None | No | - |  |
  | aliases | str | None | No | - |  |
  | categories | dict | No | - |  |
  | labels | str | None | No | - |  |
  | label_operation | Literal | No | set |  |
  | expose_to | dict | No | - |  |
  | new_entity_id | str | None | No | - |  |
  | new_device_name | str | None | No | - |  |

### ha_delete_file
- **Title**: Delete File
- **Category**: Files
- **Read-only**: False
- **Parameters**: 2 (1 required)
- **Description**: Delete a file from allowed directories in the Home Assistant config.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | path | str | Yes | - |  |
  | confirm | bool | No | False |  |

### ha_list_files
- **Title**: List Files
- **Category**: Files
- **Read-only**: True
- **Parameters**: 2 (1 required)
- **Description**: List files in a directory within the Home Assistant config directory.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | path | str | Yes | - |  |
  | pattern | str | None | No | - |  |

### ha_read_file
- **Title**: Read File
- **Category**: Files
- **Read-only**: True
- **Parameters**: 2 (1 required)
- **Description**: Read a file from the Home Assistant config directory.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | path | str | Yes | - |  |
  | tail_lines | int | None | No | - |  |

### ha_write_file
- **Title**: Write File
- **Category**: Files
- **Read-only**: False
- **Parameters**: 4 (2 required)
- **Description**: Write a file to allowed directories in the Home Assistant config.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | path | str | Yes | - |  |
  | content | str | Yes | - |  |
  | overwrite | bool | No | False |  |
  | create_dirs | bool | No | True |  |

### ha_config_list_groups
- **Title**: List Groups
- **Category**: Groups
- **Read-only**: True
- **Parameters**: 0 (0 required)
- **Description**: List all Home Assistant entity groups with their member entities.

### ha_config_remove_group
- **Title**: Remove Group
- **Category**: Groups
- **Read-only**: False
- **Parameters**: 2 (1 required)
- **Description**: Remove a service-based Home Assistant entity group via the group.remove service.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | object_id | str | Yes | - |  |
  | wait | bool | No | True |  |

### ha_config_set_group
- **Title**: Create or Update Group
- **Category**: Groups
- **Read-only**: False
- **Parameters**: 8 (1 required)
- **Description**: Create or update a service-based Home Assistant entity group via the group.set service.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | object_id | str | Yes | - |  |
  | entities | list | None | No | - |  |
  | name | str | None | No | - |  |
  | icon | str | None | No | - |  |
  | all_on | bool | None | No | - |  |
  | add_entities | list | None | No | - |  |
  | remove_entities | list | None | No | - |  |
  | wait | bool | No | True |  |

### ha_get_hacs_info
- **Title**: Get HACS Info
- **Category**: HACS
- **Read-only**: True
- **Parameters**: 7 (1 required)
- **Description**: Get HACS (Home Assistant Community Store) data — search the store or fetch repository details.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | action | Literal | Yes | - |  |
  | query | str | No |  |  |
  | category | Literal | No | - |  |
  | installed_only | bool | No | False |  |
  | max_results | int | No | 10 |  |
  | offset | int | No | 0 |  |
  | repository_id | str | None | No | - |  |

### ha_manage_hacs
- **Title**: Manage HACS
- **Category**: HACS
- **Read-only**: False
- **Parameters**: 5 (1 required)
- **Description**: Manage HACS (Home Assistant Community Store) — install/update or add custom repositories.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | action | Literal | Yes | - |  |
  | repository_id | str | None | No | - |  |
  | version | str | None | No | - |  |
  | repository | str | None | No | - |  |
  | category | Literal | No | - |  |

### ha_config_list_helpers
- **Title**: List Helpers
- **Category**: Helper Entities
- **Read-only**: True
- **Parameters**: 1 (1 required)
- **Description**: List all Home Assistant helpers of a specific type with their configurations.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | helper_type | Literal | Yes | - |  |

### ha_config_set_helper
- **Title**: Create or Update Helper
- **Category**: Helper Entities
- **Read-only**: False
- **Parameters**: 41 (1 required)
- **Description**: Create or update Home Assistant helper entities and config subentries
(28 types, unified interface). MUST call ha_get_skill_guide first.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | helper_type | Literal | Yes | - |  |
  | name | str | None | No | - |  |
  | helper_id | str | None | No | - |  |
  | entry_id | str | None | No | - |  |
  | subentry_type | str | None | No | - |  |
  | subentry_id | str | None | No | - |  |
  | show_advanced_options | bool | No | False |  |
  | icon | str | None | No | - |  |
  | area_id | str | None | No | - |  |
  | labels | str | None | No | - |  |
  | min_value | float | None | No | - |  |
  | max_value | float | None | No | - |  |
  | step | float | None | No | - |  |
  | unit_of_measurement | str | None | No | - |  |
  | options | str | None | No | - |  |
  | initial | str | None | No | - |  |
  | mode | str | None | No | - |  |
  | has_date | bool | None | No | - |  |
  | has_time | bool | None | No | - |  |
  | restore | bool | None | No | - |  |
  | duration | str | None | No | - |  |
  | monday | list | No | - |  |
  | tuesday | list | No | - |  |
  | wednesday | list | No | - |  |
  | thursday | list | No | - |  |
  | friday | list | No | - |  |
  | saturday | list | No | - |  |
  | sunday | list | No | - |  |
  | latitude | float | None | No | - |  |
  | longitude | float | None | No | - |  |
  | radius | float | None | No | - |  |
  | passive | bool | None | No | - |  |
  | user_id | str | None | No | - |  |
  | device_trackers | list | None | No | - |  |
  | picture | str | None | No | - |  |
  | tag_id | str | None | No | - |  |
  | description | str | None | No | - |  |
  | category | str | None | No | - |  |
  | config | dict | No | - |  |
  | wait | bool | No | True |  |
  | action | Literal | No | - |  |

### ha_remove_helpers_integrations
- **Title**: Remove Helper or Integration
- **Category**: Helper Entities
- **Read-only**: False
- **Parameters**: 5 (1 required)
- **Description**: Remove a Home Assistant helper or integration config entry.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | target | str | Yes | - |  |
  | helper_type | HelperTypeLiteral | None | No | - |  |
  | subentry_id | str | None | No | - |  |
  | confirm | bool | No | False |  |
  | wait | bool | No | True |  |

### ha_get_automation_traces
- **Title**: Get Automation Traces
- **Category**: History & Statistics
- **Read-only**: True
- **Parameters**: 8 (1 required)
- **Description**: Retrieve execution traces for automations and scripts to debug issues.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | automation_id | str | Yes | - |  |
  | run_id | str | None | No | - |  |
  | limit | int | No | 10 |  |
  | deduplicate | bool | No | True |  |
  | detailed | bool | No | False |  |
  | sections | str | None | No | - |  |
  | offset | int | No | 0 |  |
  | order | Literal | No | newest |  |

### ha_get_history
- **Title**: Get Entity History or Statistics
- **Category**: History & Statistics
- **Read-only**: True
- **Parameters**: 12 (1 required)
- **Description**: Retrieve historical data from Home Assistant's recorder.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_ids | str | Yes | - |  |
  | source | Literal | No | history |  |
  | start_time | str | None | No | - |  |
  | end_time | str | None | No | - |  |
  | minimal_response | bool | No | True |  |
  | significant_changes_only | bool | No | True |  |
  | limit | int | None | No | - |  |
  | offset | int | None | No | - |  |
  | period | str | No | day |  |
  | statistic_types | str | None | No | - |  |
  | order | Literal | No | desc |  |
  | fields | str | None | No | - |  |

### ha_get_logs
- **Title**: Get Logs
- **Category**: History & Statistics
- **Read-only**: True
- **Parameters**: 10 (0 required)
- **Description**: Get Home Assistant logs from various sources.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | source | Literal | No | logbook |  |
  | limit | int | None | No | - |  |
  | search | str | None | No | - |  |
  | hours_back | int | No | 1 |  |
  | entity_id | str | None | No | - |  |
  | end_time | str | None | No | - |  |
  | offset | int | No | 0 |  |
  | compact | bool | No | True |  |
  | level | str | None | No | - |  |
  | slug | str | None | No | - |  |

### ha_get_integration
- **Title**: Get Integration
- **Category**: Integrations
- **Read-only**: True
- **Parameters**: 20 (0 required)
- **Description**: Get integration (config entry) information with pagination.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entry_id | str | None | No | - |  |
  | query | str | None | No | - |  |
  | domain | str | None | No | - |  |
  | include_options | bool | No | False |  |
  | include_schema | bool | No | False |  |
  | include_subentries | bool | No | False |  |
  | include_subentry_schema | bool | No | False |  |
  | subentry_type | str | None | No | - |  |
  | subentry_id | str | None | No | - |  |
  | show_advanced_options | bool | No | False |  |
  | exact_match | bool | No | True |  |
  | limit | int | No | 50 |  |
  | offset | int | No | 0 |  |
  | include_diagnostics | bool | No | False |  |
  | device_id | str | None | No | - |  |
  | diagnostics_fields | list | None | No | - |  |
  | diagnostics_truncate_at_bytes | int | None | No | - |  |
  | diagnostics_data_path | str | None | No | - |  |
  | diagnostics_data_offset | int | None | No | 0 |  |
  | diagnostics_data_limit | int | None | No | - |  |

### ha_get_system_health
- **Title**: Get System Health (incl. ZHA/Z-Wave/integration diagnostics)
- **Category**: Integrations
- **Read-only**: True
- **Parameters**: 9 (0 required)
- **Description**: Get Home Assistant system health, including Zigbee (ZHA), Z-Wave JS, and per-integration diagnostics dumps.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | include | str | None | No | - |  |
  | include_dismissed_repairs | bool | None | No | False |  |
  | config_entry_id | str | None | No | - |  |
  | device_id | str | None | No | - |  |
  | diagnostics_fields | list | None | No | - |  |
  | diagnostics_truncate_at_bytes | int | No | - |  |
  | diagnostics_data_path | str | None | No | - |  |
  | diagnostics_data_offset | int | No | 0 |  |
  | diagnostics_data_limit | int | No | - |  |

### ha_set_integration_enabled
- **Title**: Set Integration Enabled
- **Category**: Integrations
- **Read-only**: False
- **Parameters**: 2 (2 required)
- **Description**: Enable/disable integration (config entry).
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entry_id | str | Yes | - |  |
  | enabled | bool | Yes | - |  |

### ha_config_get_category
- **Title**: Get Category
- **Category**: Labels & Categories
- **Read-only**: True
- **Parameters**: 2 (1 required)
- **Description**: Get category info - list all categories for a scope or get a specific one by ID.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | scope | str | Yes | - |  |
  | category_id | str | None | No | - |  |

### ha_config_get_label
- **Title**: Get Label
- **Category**: Labels & Categories
- **Read-only**: True
- **Parameters**: 1 (0 required)
- **Description**: Get label info - list all labels or get a specific one by ID.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | label_id | str | None | No | - |  |

### ha_config_remove_category
- **Title**: Remove Category
- **Category**: Labels & Categories
- **Read-only**: False
- **Parameters**: 2 (2 required)
- **Description**: Delete a Home Assistant category.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | scope | str | Yes | - |  |
  | category_id | str | Yes | - |  |

### ha_config_remove_label
- **Title**: Remove Label
- **Category**: Labels & Categories
- **Read-only**: False
- **Parameters**: 1 (1 required)
- **Description**: Delete a Home Assistant label.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | label_id | str | Yes | - |  |

### ha_config_set_category
- **Title**: Create or Update Category
- **Category**: Labels & Categories
- **Read-only**: False
- **Parameters**: 4 (2 required)
- **Description**: Create or update a Home Assistant category.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | name | str | Yes | - |  |
  | scope | str | Yes | - |  |
  | category_id | str | None | No | - |  |
  | icon | str | None | No | - |  |

### ha_config_set_label
- **Title**: Create or Update Label
- **Category**: Labels & Categories
- **Read-only**: False
- **Parameters**: 5 (1 required)
- **Description**: Create or update a Home Assistant label.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | name | str | Yes | - |  |
  | label_id | str | None | No | - |  |
  | color | str | None | No | - |  |
  | icon | str | None | No | - |  |
  | description | str | None | No | - |  |

### ha_config_get_scene
- **Title**: Get Scene Config
- **Category**: Scenes
- **Read-only**: True
- **Parameters**: 1 (1 required)
- **Description**: Retrieve Home Assistant scene configuration.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | scene_id | str | Yes | - |  |

### ha_config_remove_scene
- **Title**: Remove Scene
- **Category**: Scenes
- **Read-only**: False
- **Parameters**: 2 (1 required)
- **Description**: Delete a Home Assistant scene.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | scene_id | str | Yes | - |  |
  | wait | bool | No | True |  |

### ha_config_set_scene
- **Title**: Create or Update Scene
- **Category**: Scenes
- **Read-only**: False
- **Parameters**: 6 (1 required)
- **Description**: Create or update a Home Assistant scene. MUST call ha_get_skill_guide first.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | scene_id | str | Yes | - |  |
  | config | dict | No | - |  |
  | python_transform | str | None | No | - |  |
  | config_hash | str | None | No | - |  |
  | category | str | None | No | - |  |
  | wait | bool | No | True |  |

### ha_config_get_script
- **Title**: Get Script Config
- **Category**: Scripts
- **Read-only**: True
- **Parameters**: 1 (1 required)
- **Description**: Retrieve Home Assistant script configuration.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | script_id | str | Yes | - |  |

### ha_config_remove_script
- **Title**: Remove Script
- **Category**: Scripts
- **Read-only**: False
- **Parameters**: 2 (1 required)
- **Description**: Delete a Home Assistant script.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | script_id | str | Yes | - |  |
  | wait | bool | No | True |  |

### ha_config_set_script
- **Title**: Create or Update Script
- **Category**: Scripts
- **Read-only**: False
- **Parameters**: 6 (1 required)
- **Description**: Create or update a Home Assistant script. MUST call ha_get_skill_guide first.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | script_id | str | Yes | - |  |
  | config | dict | No | - |  |
  | python_transform | str | None | No | - |  |
  | config_hash | str | None | No | - |  |
  | category | str | None | No | - |  |
  | wait | bool | No | True |  |

### ha_get_overview
- **Title**: Get System Overview
- **Category**: Search & Discovery
- **Read-only**: True
- **Parameters**: 10 (0 required)
- **Description**: Get AI-friendly system overview with intelligent categorization.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | detail_level | Literal | No | minimal |  |
  | domains | str | None | No | - |  |
  | limit | int | None | No | - |  |
  | offset | int | No | 0 |  |
  | max_entities_per_domain | int | None | No | - |  |
  | include_state | bool | None | No | - |  |
  | include_entity_id | bool | None | No | - |  |
  | include_notifications | bool | None | No | True |  |
  | include_dismissed_repairs | bool | None | No | False |  |
  | fields | str | None | No | - |  |

### ha_get_state
- **Title**: Get Entity State
- **Category**: Search & Discovery
- **Read-only**: True
- **Parameters**: 3 (1 required)
- **Description**: Get current status, state, and attributes of one or more entities (lights, switches, sensors, climate, covers, locks, fans, etc.).
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |
  | fields | str | None | No | - |  |
  | attribute_keys | str | None | No | - |  |

### ha_search
- **Title**: Search
- **Category**: Search & Discovery
- **Read-only**: True
- **Parameters**: 15 (0 required)
- **Description**: Search for entities (lights, sensors, switches, climate, etc.) by name, domain, or area — AND inside automation/script/scene/helper/dashboard configur
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | query | str | None | No | - |  |
  | domain_filter | str | None | No | - |  |
  | area_filter | str | None | No | - |  |
  | search_types | str | None | No | - |  |
  | limit | int | No | 10 |  |
  | offset | int | No | 0 |  |
  | exact_match | bool | No | True |  |
  | include_hidden | bool | No | True |  |
  | include_config | bool | No | False |  |
  | group_by_domain | bool | No | False |  |
  | per_domain_limit | int | None | No | - |  |
  | state_filter | str | None | No | - |  |
  | result_fields | str | None | No | - |  |
  | fields | str | None | No | - |  |
  | config_time_budget | float | None | No | - |  |

### ha_bulk_control
- **Title**: Bulk Control
- **Category**: Service & Device Control
- **Read-only**: False
- **Parameters**: 2 (1 required)
- **Description**: Control multiple devices with bulk operation support and WebSocket tracking.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | operations | list | Yes | - |  |
  | parallel | bool | No | True |  |

### ha_call_event
- **Title**: Call Event
- **Category**: Service & Device Control
- **Read-only**: False
- **Parameters**: 2 (1 required)
- **Description**: Execute a custom event on the Home Assistant event bus.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | event_type | str | Yes | - |  |
  | data | dict | None | No | - |  |

### ha_call_service
- **Title**: Call Service
- **Category**: Service & Device Control
- **Read-only**: False
- **Parameters**: 9 (2 required)
- **Description**: Execute Home Assistant services to control entities and trigger automations.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | domain | str | Yes | - |  |
  | service | str | Yes | - |  |
  | entity_id | str | None | No | - |  |
  | data | dict | None | No | - |  |
  | return_response | bool | No | False |  |
  | wait | bool | No | True |  |
  | verbose | bool | No | False |  |
  | result_fields | str | None | No | - |  |
  | result_attribute_keys | str | None | No | - |  |

### ha_get_operation_status
- **Title**: Get Operation Status
- **Category**: Service & Device Control
- **Read-only**: True
- **Parameters**: 2 (1 required)
- **Description**: Check status of one or more device operations with real-time WebSocket verification.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | operation_id | str | Yes | - |  |
  | timeout_seconds | int | No | 10 |  |

### ha_list_services
- **Title**: List Available Services
- **Category**: Service & Device Control
- **Read-only**: True
- **Parameters**: 7 (0 required)
- **Description**: List available Home Assistant services with optional pagination and detail control.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | domain | str | None | No | - |  |
  | query | str | None | No | - |  |
  | limit | int | No | 50 |  |
  | offset | int | No | 0 |  |
  | detail_level | Literal | No | summary |  |
  | service_fields | str | None | No | - |  |
  | fields | str | None | No | - |  |

### ha_config_set_yaml
- **Title**: Raw YAML Config Edit
- **Category**: System
- **Read-only**: False
- **Parameters**: 5 (2 required)
- **Description**: Update raw YAML configuration in configuration.yaml or packages/*.yaml (LAST RESORT). MUST call ha_get_skill_guide first.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | yaml_path | str | Yes | - |  |
  | action | str | Yes | - |  |
  | content | str | None | No | - |  |
  | file | str | No | configuration.yaml |  |
  | backup | bool | No | True |  |

### ha_get_updates
- **Title**: Get Updates
- **Category**: System
- **Read-only**: True
- **Parameters**: 3 (0 required)
- **Description**: Get update information -- list all updates or get details for a specific one.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | None | No | - |  |
  | include_skipped | bool | No | False |  |
  | include_release_notes | bool | No | False |  |

### ha_manage_backup
- **Title**: Manage Backups
- **Category**: System
- **Read-only**: False
- **Parameters**: 10 (2 required)
- **Description**: Polymorphic backup tool. See the tool description for the routing matrix.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | scope | Literal | Yes | - |  |
  | action | Literal | Yes | - |  |
  | name | str | None | No | - |  |
  | backup_id | str | None | No | - |  |
  | restore_database | bool | No | False |  |
  | domain | str | None | No | - |  |
  | entity_id | str | None | No | - |  |
  | backup_name | str | None | No | - |  |
  | older_than_days | int | None | No | - |  |
  | limit | int | No | 200 |  |

### ha_manage_custom_tool
- **Title**: Custom Tool
- **Category**: System
- **Read-only**: False
- **Parameters**: 5 (0 required)
- **Description**: Create and run a custom tool in a sandbox, or manage saved custom tools.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | code | str | None | No | - |  |
  | justification | str | None | No | - |  |
  | save_as | str | None | No | - |  |
  | run_saved | str | None | No | - |  |
  | list_saved | bool | No | False |  |

### ha_reload_core
- **Title**: Reload Core Components
- **Category**: System
- **Read-only**: False
- **Parameters**: 1 (0 required)
- **Description**: Reload Home Assistant configuration without full restart.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | target | str | No | all |  |

### ha_restart
- **Title**: Restart Home Assistant
- **Category**: System
- **Read-only**: False
- **Parameters**: 1 (0 required)
- **Description**: Restart Home Assistant.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | confirm | bool | No | False |  |

### ha_get_todo
- **Title**: Get Todo
- **Category**: Todo Lists
- **Read-only**: True
- **Parameters**: 2 (0 required)
- **Description**: Get todo lists or items - list all todo lists or get items from a specific list.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | None | No | - |  |
  | status | Literal | No | - |  |

### ha_remove_todo_item
- **Title**: Remove Todo Item
- **Category**: Todo Lists
- **Read-only**: False
- **Parameters**: 2 (2 required)
- **Description**: Remove an item from a Home Assistant todo list.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |
  | item | str | Yes | - |  |

### ha_set_todo_item
- **Title**: Set Todo Item
- **Category**: Todo Lists
- **Read-only**: False
- **Parameters**: 8 (1 required)
- **Description**: Create or update a todo item in Home Assistant.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | entity_id | str | Yes | - |  |
  | summary | str | None | No | - |  |
  | item | str | None | No | - |  |
  | status | Literal | No | - |  |
  | description | str | None | No | - |  |
  | due_date | str | None | No | - |  |
  | due_datetime | str | None | No | - |  |
  | rename | str | None | No | - |  |

### ha_eval_template
- **Title**: Evaluate Template
- **Category**: Utilities
- **Read-only**: True
- **Parameters**: 3 (1 required)
- **Description**: Evaluate Jinja2 templates using Home Assistant's template engine.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | template | str | Yes | - |  |
  | timeout | int | No | 3 |  |
  | report_errors | bool | No | True |  |

### ha_install_mcp_tools
- **Title**: Install MCP Tools Component
- **Category**: Utilities
- **Read-only**: False
- **Parameters**: 1 (0 required)
- **Description**: Install the ha_mcp_tools custom component via HACS.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | restart | bool | No | False |  |

### ha_report_issue
- **Title**: Report Issue or Feedback
- **Category**: Utilities
- **Read-only**: True
- **Parameters**: 1 (0 required)
- **Description**: Collect diagnostic information for filing issue reports or feedback.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | tool_call_count | int | No | 10 |  |

### ha_get_zone
- **Title**: Get Zone
- **Category**: Zones
- **Read-only**: True
- **Parameters**: 1 (0 required)
- **Description**: Get zone information - list all zones or get details for a specific one.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | zone_id | str | None | No | - |  |

### ha_remove_zone
- **Title**: Remove Zone
- **Category**: Zones
- **Read-only**: False
- **Parameters**: 1 (1 required)
- **Description**: Remove a Home Assistant zone.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | zone_id | str | Yes | - |  |

### ha_set_zone
- **Title**: Set Zone
- **Category**: Zones
- **Read-only**: False
- **Parameters**: 7 (0 required)
- **Description**: Create or update a Home Assistant zone.
  | Parameter | Type | Required | Default | Description |
  |-----------|------|----------|---------|-------------|
  | name | str | None | No | - |  |
  | latitude | float | None | No | - |  |
  | longitude | float | None | No | - |  |
  | zone_id | str | None | No | - |  |
  | radius | float | None | No | - |  |
  | icon | str | None | No | - |  |
  | passive | bool | None | No | - |  |

## Tools With Missing Descriptions
All tools have descriptions.

## Parameter Statistics
- Most params: 41 (ha_config_set_helper)
- Least params: 0
- Average params per tool: 5.2

**Report generated by extract_tools.py**
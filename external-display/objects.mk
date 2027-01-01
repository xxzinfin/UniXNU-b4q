# Read the upstream selection without running kernel build targets.
DISPLAY_ROOT := build/dp/src/vendor/qcom/opensource/display-drivers
CONFIG_ARCH_WAIPIO := y
CONFIG_THERMAL_OF := y
CONFIG_DEBUG_FS := y
include $(DISPLAY_ROOT)/msm/Kbuild
.PHONY: print-objects
print-objects:
	@echo $(sort $(msm_drm-y))
CONFIG_USB_HW_PARAM := y
CONFIG_USB_TYPEC_MANAGER_NOTIFIER := m
include build/dp/src/kernel_platform/msm-kernel/drivers/usb/typec/manager/Makefile
.PHONY: print-manager
print-manager:
	@echo $(usb_typec_manager-y)

/* Offline build only. GKI kheaders lack the vendor's of_fdt_get_ddrtype().
 * Use the DT path/property observed on this device. No assumed DRAM type.
 */
#include <linux/of.h>
static inline int b4q_offline_ddr_type(void)
{
	struct device_node *memory = of_find_node_by_path("/memory");
	u32 type;
	int err;

	if (!memory)
		return -ENODEV;
	err = of_property_read_u32(memory, "ddr_device_type", &type);
	of_node_put(memory);
	return err ? err : (int)type;
}

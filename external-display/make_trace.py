"""Generate an observation-only patch. Paths are relative to the b4q superproject."""
import difflib
from pathlib import Path
here=Path(__file__).resolve().parent
src=here.parent/'sources/b4q-dp-lab'
msm='vendor/qcom/opensource/display-drivers/msm/'
manager='kernel_platform/msm-kernel/drivers/usb/typec/manager/usb_typec_manager_notifier.c'
diff=[]
def annotate(file, changes):
    orig=(src/file).read_text()
    s=orig
    for anchor,addition in changes:
        if s.count(anchor)!=1: raise ValueError((file,anchor,s.count(anchor)))
        s=s.replace(anchor,anchor+'\n'+addition)
    diff.extend(difflib.unified_diff(orig.splitlines(True),s.splitlines(True),'a/'+file,'b/'+file))
annotate(manager,[
    ('blocking_notifier_call_chain(&(typec_manager.manager_notifier),\n\t\t\t\tevent_work->event.id, &(event_work->event));',
     '\tif (event_work->event.dest == PDIC_NOTIFY_DEV_DP)\n'
     '\t\tpr_info_ratelimited("B4QDP manager support=%d id=%d notify=%d\\n",\n'
     '\t\t\t(int)typec_manager.dp.is_support, (int)event_work->event.id, ret);')])
annotate(msm+'sde/sde_kms.c',[
    ('sde_kms->dp_display_count = dp_display_get_num_of_displays();',
     '\tpr_info("B4QDP kms detected=%u\\n", (unsigned int)sde_kms->dp_display_count);'),
    ('DRM_MODE_CONNECTOR_DisplayPort);',
     '\t\tpr_info("B4QDP kms connector=%d\\n", !IS_ERR_OR_NULL(connector));')])
annotate(msm+'msm_drv.c',[
    ('node = of_parse_phandle(np, "connectors", i);\n\t\t\tif (!node)\n\t\t\t\tbreak;',
     '\t\t\tif (!strncmp(node->name, "qcom,dp_display", 15))\n'
     '\t\t\t\tpr_info("B4QDP match index=%u secdp=%d\\n", i, IS_ENABLED(CONFIG_SECDP));')])
annotate(msm+'dp/dp_display.c',[
    ('msm_register_vm_event(master, dev, &vm_event_ops,\n\t\t\t(void *)&dp->dp_display);\nend:',
     '\tpr_info("B4QDP bind rc=%d\\n", rc);'),
    ('rc = component_add(&pdev->dev, &dp_display_comp_ops);',
     '\tpr_info("B4QDP probe component=%d secdp=%d\\n", rc, IS_ENABLED(CONFIG_SECDP));'),
    ('secdp_pdic_noti_cb, MANAGER_NOTIFY_PDIC_DP);',
     '\tpr_info("B4QDP pdic register=%d\\n", rc);'),
    ('\t\tsecdp_pdic_handle_linkconf(dp, &noti);',
     '\t\tpr_info_ratelimited("B4QDP pdic link pin=%d\\n", (int)noti.sub1);'),
    ('\t\tsecdp_pdic_handle_hpd(dp, &noti);',
     '\t\tpr_info_ratelimited("B4QDP pdic hpd=%d\\n", (int)noti.sub1);'),
    ('rc = dp->aux->aux_switch(dp->aux, true, dp->hpd->orientation);',
     '\t\tpr_info_ratelimited("B4QDP aux switch=%d\\n", rc);')])
annotate(msm+'dp/dp_altmode.c',[
    ('hpd_irq = (dp_data & ALTMODE_HPD_IRQ_MASK) >> 7;',
     '\tpr_info_ratelimited("B4QDP glink pin=%d hpd=%d irq=%d\\n", pin, hpd_state, hpd_irq);')])
annotate(msm+'dp/dp_aux.c',[
    ('ret = dp_aux_cmd_fifo_tx(aux, msg);\n\tif ((ret < 0) && !atomic_read(&aux->aborted)) {',
     '\t\tpr_info_ratelimited("B4QDP aux tx_error=%ld\\n", (long)ret);'),
    ('\t\tif (aux->read)\n\t\t\tdp_aux_cmd_fifo_rx(aux, msg);',
     '\t\tif (aux->read && ((aux->native && msg->address == 0) ||\n'
     '\t\t    (!aux->native && msg->address == 0x50)))\n'
     '\t\t\tpr_info_ratelimited("B4QDP aux rx kind=%s length=%zu\\n",\n'
     '\t\t\t\taux->native ? "DPCD" : "EDID", (size_t)msg->size);')])
(here/'b4q-dp-trace.patch').write_text(''.join(diff))

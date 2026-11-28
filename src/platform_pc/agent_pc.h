/*
 * agent_pc.h - binary stdin/stdout RL agent server for pokefirered PC (--agent).
 */
#ifndef PFR_AGENT_PC_H
#define PFR_AGENT_PC_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

void pc_agent_enable(void);
bool pc_agent_enabled(void);
uint16_t pc_agent_input(uint64_t frame);
void pc_agent_on_frame(uint64_t frame, const uint32_t *argb);

#ifdef __cplusplus
}
#endif

#endif /* PFR_AGENT_PC_H */

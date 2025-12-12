import { IconButton } from "@chakra-ui/react"
import { BsThreeDotsVertical } from "react-icons/bs"
import { MenuContent, MenuRoot, MenuTrigger } from "../ui/menu"

import type { MonitoringPublic } from "@/client"
import DeleteMonitoring from "./DeleteMonitoring"
import EditMonitoring from "./EditMonitoring"

interface MonitoringActionsMenuProps {
  monitoring: MonitoringPublic
}

export const MonitoringActionsMenu = ({
  monitoring,
}: MonitoringActionsMenuProps) => {
  return (
    <MenuRoot>
      <MenuTrigger asChild>
        <IconButton
          variant="ghost"
          color="inherit"
          aria-label="Monitoring actions menu"
        >
          <BsThreeDotsVertical />
        </IconButton>
      </MenuTrigger>
      <MenuContent>
        <EditMonitoring monitoring={monitoring} />
        <DeleteMonitoring id={monitoring.id} />
      </MenuContent>
    </MenuRoot>
  )
}

import { IconButton } from "@chakra-ui/react"
import { BsThreeDotsVertical } from "react-icons/bs"

import { MenuContent, MenuRoot, MenuTrigger } from "@/components/ui/menu"
import DeleteScene from "./DeleteScene"

interface SceneActionsMenuProps {
  sceneId: string
}

export const SceneActionsMenu = ({ sceneId }: SceneActionsMenuProps) => {
  return (
    <MenuRoot>
      <MenuTrigger asChild>
        <IconButton
          variant="ghost"
          color="inherit"
          aria-label="Scene actions menu"
        >
          <BsThreeDotsVertical />
        </IconButton>
      </MenuTrigger>
      <MenuContent>
        <DeleteScene id={sceneId} />
      </MenuContent>
    </MenuRoot>
  )
}
